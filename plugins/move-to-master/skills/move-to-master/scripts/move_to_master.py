#!/usr/bin/env python3
"""Move to Master v0.5. Local Git evidence collector and ledger. Never executes plan commands."""
import argparse, datetime, fcntl, hashlib, json, os, re, subprocess, tempfile, uuid
from pathlib import Path

def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()

def fingerprint(path):
    p = Path(path)
    if p.is_symlink():
        raise ValueError(f"Use resolved paths and record link targets separately: {p}")
    if p.is_dir():
        return digest([(x.name, fingerprint(x)) for x in sorted(p.iterdir())])
    if not p.is_file():
        raise ValueError(f"Missing or unsupported path: {p}")
    h = hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda: f.read(1048576), b''):
            h.update(chunk)
    return [p.stat().st_mode, h.hexdigest()]

def save(path, obj):
    with tempfile.NamedTemporaryFile(mode='w', dir=path.parent, delete=False) as f:
        json.dump(obj, f, indent=2, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def order(steps):
    done = []
    def visit(n, path):
        if n in path:
            raise ValueError('Cycle: '+' -> '.join(path+[n]))
        if n in done:
            return
        if n not in steps:
            raise ValueError('Unknown dependency '+n)
        s = steps[n]
        for field in ['facts','recipe','inputs','outputs']:
            if not s.get(field):
                raise ValueError(f'{n}: missing {field}')
        for field in ['inputs','outputs','needs']:
            paths = s.get(field, [])
            if not isinstance(paths,list) or not all(isinstance(x,str) for x in paths):
                raise ValueError(f'{n}: invalid {field}')
            if field!='needs' and not all(Path(x).is_absolute() for x in paths):
                raise ValueError(f'{n}: absolute paths required')
        for x in s.get('needs',[]):
            visit(x,path+[n])
        done.append(n)
    for n in steps:
        visit(n,[])
    return done

def inspect(steps, records):
    cache, rows = {}, {}
    def hashes(paths):
        for p in paths:
            if p not in cache:
                cache[p]=fingerprint(p)
        return {p:cache[p] for p in paths}
    for n in order(steps):
        s=steps[n]
        r=records.get(n,{})
        deps=s.get('needs',[])
        wait=[x for x in deps if rows[x]['status']!='reuse']
        row=rows[n]=dict(outputs=s['outputs'], needs=deps, note=r.get('note',''),
                         last=r.get('result'), recipe=s['recipe'])
        running=r.get('result')=='running'
        if wait:
            status, why='waiting', 'needs '+', '.join(wait)
        else:
            try:
                up={x:records[x]['evidence'] for x in deps}
                files=hashes(s['inputs'])
                for ref in s.get('watch_refs',[]):
                    files['ref:'+ref]=subprocess.check_output(
                        ['git','rev-parse','--verify','--end-of-options',ref+'^{commit}'],
                        text=True,stderr=subprocess.DEVNULL).strip()
                key=digest([s,files,up])
                snap=dict(files=files,dependencies=up,settings={k:digest(v) for k,v in s.items()})
                row.update(key=key,snapshot=snap)
                if not r:
                    status,why='pending','no attempt'
                elif r['key']!=key:
                    old=r.get('snapshot',{})
                    changes=[k for group,values in snap.items() for k in sorted(set(values)|set(old.get(group,{})))
                             if values.get(k)!=old.get(group,{}).get(k)]
                    status,why='stale','changed: '+(', '.join(changes) if old else 'legacy input, recipe or dependency')
                elif r['result']!='pass':
                    status,why=r['result'],r.get('note') or 'unfinished or unsuccessful'
                else:
                    status,why='reuse','verified'
                    for p in s['outputs']:
                        try:
                            if hashes([p])[p]!=r['outputs'].get(p):
                                status,why='stale','output changed: '+p
                                break
                        except (OSError,ValueError,subprocess.CalledProcessError) as e:
                            status,why='stale',str(e)
                            break
                    if status=='reuse' and r['evidence']!=digest([key,r['outputs']]):
                        status,why='blocked','inconsistent evidence'
            except (OSError,ValueError,subprocess.CalledProcessError) as e:
                status,why='unverified',str(e)
        if running:
            status='running'
            why='verify worker before restart, '+why
        row.update(status=status,reason=why)
    return rows

def report(run,plan,rows):
    ready=[n for n,r in rows.items() if r['status'] in ('pending','stale','fail')]
    hold=[n for n,r in rows.items() if r['status'] in ('running','blocked','unverified')]
    done=sum(r['status']=='reuse' for r in rows.values())
    action=('Define plan steps' if not rows else 'Review and run '+ready[0] if ready else
            'Resolve '+hold[0] if hold else 'Review coverage and current target before sign-off')
    clean={n:{k:v for k,v in r.items() if k not in ('snapshot','key')} for n,r in rows.items()}
    return dict(run=run,context=plan.get('context',{}),verified=done,total=len(rows),
                ready=ready,attention=hold,next=action,steps=clean)

def git_bytes(*args):
    return subprocess.check_output(
        ['git', '--no-replace-objects', *args],
        env=dict(os.environ, LC_ALL='C', GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1'))


def comparison(cache, left, right, refresh):
    """Cache raw tree differences independently of policy and worktree state."""
    key = dict(schema=1, left=left, right=right)
    path = cache / (digest(key) + '.json')
    if not refresh and path.is_file() and not path.is_symlink():
        try:
            obj = json.loads(path.read_bytes())
            if (obj['key'] == key and isinstance(obj['changes'], list)
                    and obj['checksum'] == digest([key, obj['changes']])):
                return obj['changes'], True, path
        except (ValueError, TypeError, KeyError):
            pass

    raw = git_bytes('diff-tree', '--no-commit-id', '-r', '--raw', '-z',
                    '--no-abbrev', '--no-renames', '--no-ext-diff', '--no-textconv',
                    '--ignore-submodules=none', left, right, '--')
    fields = raw.split(b'\0')
    if fields.pop() or len(fields) % 2:
        raise ValueError('incomplete Git diff')
    changes = []
    for header, name in zip(fields[::2], fields[1::2]):
        old, new, before, after, status = header[1:].decode('ascii').split()
        changes.append(dict(path=name.decode('utf8', 'surrogateescape'), status=status,
                            modes=[old, new], objects=[before, after]))
    changes.sort(key=lambda row: row['path'])
    save(path, dict(key=key, changes=changes, checksum=digest([key, changes])))
    return changes, False, path


def route(phase, reasons, regression):
    skills = ['differential-review']
    if reasons:
        skills.append('variant-analysis')
    if phase == 'verify':
        skills.append('post-patch-validation')
        if reasons or regression:
            skills.append('regression-hunt')
    return skills


def collect(args, directory):
    refs = dict(A=args.target, B=args.before, C=args.after)
    if args.candidate:
        refs['D'] = args.candidate
    pins = {k: git_bytes('rev-parse', '--verify', '--end-of-options',
                         ref + '^{commit}').decode().strip() for k, ref in refs.items()}
    if pins['B'] == pins['C']:
        raise ValueError('empty source range')
    for left, right in [('B', 'C')] + ([('A', 'D')] if 'D' in pins else []):
        git_bytes('merge-base', '--is-ancestor', pins[left], pins[right])
    bases = sorted(git_bytes('merge-base', '--all', pins['A'], pins['C']).decode().split())
    cache = directory / 'git-evidence-v1'
    if cache.is_symlink():
        raise ValueError('unexpected symlink in cache')
    cache.mkdir(exist_ok=True)
    pairs = ['BC', 'BA'] + (['AD'] if 'D' in pins else [])
    files, comparisons = {}, {}
    for pair in pairs:
        rows, hit, path = comparison(cache, pins[pair[0]], pins[pair[1]], args.refresh)
        files[pair] = {row['path'] for row in rows}
        comparisons[pair] = dict(cache_hit=hit, count=len(rows), artifact=str(path))
    overlap = sorted(files['BC'] & files['BA'])
    changed = files['BC'] | files.get('AD', set())
    reasons = []
    if args.high_risk:
        reasons.append('explicit escalation')
    if overlap:
        reasons.append('target also differs on source paths')
    if len(changed) > 1:
        reasons.append('multiple paths')
    if not files['BC'] or ('AD' in files and not files['AD']):
        reasons.append('empty tree delta')
    if any(Path(name).suffix.lower() in {'.json', '.yaml', '.yml', '.toml', '.ini', '.xml'}
           for name in changed):
        reasons.append('configuration path')
    print(json.dumps(dict(pins=pins, merge_bases=bases, comparisons=comparisons,
                          changed_count=len(changed), paths=sorted(changed)[:30],
                          overlap_count=len(overlap), overlap=overlap[:30],
                          phase=args.phase, escalation=reasons,
                          skills=route(args.phase, reasons, args.regression)),
                     sort_keys=True, indent=2))


def main():
    os.umask(0o077)
    ap=argparse.ArgumentParser(prog='move-to-master',description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""From a Git worktree (Python 3.9+, macOS/Linux):
  move-to-master init demo
  Edit the printed plan.json, e.g.
  {"context":{"phase":"verify","A":"pinned SHA"},"steps":{
    "build":{"recipe":"cc /work/a.c -o /work/app","facts":{"cc":"clang 18"},
             "inputs":["/work/a.c"],"outputs":["/work/app"]},
    "test":{"needs":["build"],"recipe":"run fixture","facts":{"oracle":"exit 0"},
            "inputs":["/work/fixture"],"outputs":["/work/result.log"]}}}

  move-to-master status demo
  move-to-master resume demo --json
  TOKEN=$(move-to-master begin demo build)
  Run the reviewed build yourself. Check its outputs before recording pass.
  move-to-master finish demo build --token "$TOKEN" --result pass --note "built"
  move-to-master ledger demo
  move-to-master resume demo

Use fail or blocked for unsuccessful attempts. For interrupted attempts,
verify the worker has stopped, then begin again with --token OLD_TOKEN
from state.json. Use the new token for finish. One coordinator edits the plan.
Use optional "watch_refs":["refs/heads/master"] on integration steps to
detect local ref movement. No automatic fetch. Refresh facts yourself.
Context is descriptive. Include all relevant inputs, facts and dependencies.
Use absolute file/directory paths without symlinks. Avoid generated outputs
inside inputs. Status hashes declared paths. Resume only plans, never executes.
Runs live under the Git common directory in move-to-master-v2 for compatibility.
The first write upgrades v2 state and saves state.v2.json. Do not mix writers.
Keep state private. Ledger records attempts, not command transcripts.""")
    ap.add_argument('--version',action='version',version='%(prog)s 0.5.0')
    sub=ap.add_subparsers(dest='cmd',required=True)
    for cmd in ('list','init','status','resume','ledger','begin','finish'):
        p=sub.add_parser(cmd)
        if cmd!='list':
            p.add_argument('run')
        if cmd in ('status','resume','ledger','list'):
            p.add_argument('--json',action='store_true')
        if cmd in ('begin','finish'):
            p.add_argument('step')
            p.add_argument('--token',required=cmd=='finish',help='previous token for interrupted restart')
        if cmd=='finish':
            p.add_argument('--result',required=True,choices=['pass','fail','blocked'])
            p.add_argument('--note',default='')
    p = sub.add_parser("collect", help="Compare pinned Git trees and select Codex skills (JSON)")
    p.add_argument("run")
    for ref in ("before", "after", "target"):
        p.add_argument("--" + ref, required=True)
    p.add_argument("--candidate", help="Committed candidate based on target")
    p.add_argument("--phase", choices=("assess", "port", "verify"), default="assess")
    p.add_argument("--high-risk", action="store_true", help="Escalate for semantic risk")
    p.add_argument("--regression", action="store_true", help="Request independent verification replay")
    p.add_argument("--refresh", action="store_true", help="Recompute cached comparisons")
    a = ap.parse_args()
    if a.cmd == "collect":
        if a.phase == "verify" and not a.candidate:
            ap.error("verification requires --candidate")
        if a.regression and a.phase != "verify":
            ap.error("--regression requires --phase verify")
    root=Path(subprocess.check_output(['git','rev-parse','--git-common-dir'],text=True).strip()).resolve()/'move-to-master-v2'
    if a.cmd=='list':
        paths=[str(x) for x in sorted(root.glob('*/plan.json'))]
        print(json.dumps(paths) if a.json else '\n'.join(paths))
        return
    if not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,95}',a.run):
        ap.error('invalid run ID')
    d=root/a.run
    plan,state=d/'plan.json',d/'state.json'
    if a.cmd=='init':
        d.mkdir(parents=True,exist_ok=False)
        save(state,dict(version=3,steps={},ledger=[]))
        save(plan,dict(context={},steps={}))
        print(plan)
        return
    with (d/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        if a.cmd == "collect":
            return collect(a, d)
        data=json.loads(state.read_text())
        records=data['steps']
        legacy=data['version']==2
        if legacy:
            data.update(version=3,ledger=[dict(event='import',step=n,**r) for n,r in records.items()])
        if data['version']!=3:
            ap.error('unsupported state version')
        log=data['ledger']
        if a.cmd=='ledger':
            if a.json:
                print(json.dumps(log,indent=2))
            else:
                for e in log:
                    print(e.get('finished') or e.get('started','?'),e['event'],e['step'],e['result'],e.get('note',''))
            return
        spec=json.loads(plan.read_text())
        steps=spec['steps']
        rows=inspect(steps,records)
        if a.cmd in ('status','resume'):
            out=report(a.run,spec,rows)
            if a.json:
                print(json.dumps(out,indent=2))
                return
            print(a.run, str(out['verified'])+'/'+str(out['total']), 'verified |', plan)
            print('Context',json.dumps(out['context'],ensure_ascii=False))
            for n,r in rows.items():
                if a.cmd=='resume' and r['status']=='reuse':
                    continue
                print(f"{r['status']:12} {n}  {r['reason']}")
                if a.cmd=='status':
                    print('  artifacts:',*r['outputs'])
                elif n in out['ready']:
                    print('  recipe:',r['recipe'])
            print('Ready:',', '.join(out['ready']) or 'none')
            print('Next:',out['next'])
            return
        n=a.step
        row=rows[n]
        r=records.get(n,{})
        if 'key' not in row or row['status']=='reuse':
            ap.error(row['reason'])
        if a.cmd=='begin':
            if r.get('result')=='running':
                if not a.token or a.token!=r['token']:
                    ap.error('verify worker stopped, then restart with previous --token')
                log.append(dict(event='abandoned',step=n,finished=now(),**r))
            r=dict(result='running',started=now(),token=uuid.uuid4().hex,key=row['key'],snapshot=row['snapshot'])
        else:
            if r.get('result')!='running' or a.token!=r['token'] or row['key']!=r['key']:
                ap.error('stale token, changed inputs or no active attempt')
            r=dict(r,finished=now(),note=a.note,result=a.result)
            if a.result=='pass':
                r['outputs']={p:fingerprint(p) for p in steps[n]['outputs']}
                r['evidence']=digest([r['key'],r['outputs']])
        records[n]=r
        log.append(dict(event=a.cmd,step=n,**r))
        if legacy and not (d/'state.v2.json').exists():
            save(d/'state.v2.json',json.loads(state.read_text()))
        save(state,data)
        if a.cmd=='begin':
            print(r['token'])

if __name__=='__main__':
    try:
        main()
    except (KeyError,ValueError,OSError,TypeError,AttributeError,subprocess.CalledProcessError) as e:
        raise SystemExit(f'Checkpoint unavailable: {e}')
