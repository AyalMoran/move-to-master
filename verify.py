"""Offline release integrity and external tool checks. Does not execute upstream code."""
from pathlib import Path
import hashlib, json, shutil, subprocess, sys
p=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'plugins/move-to-master'
data=json.loads((p/'upstream.lock.json').read_text())
def check(ok,what):
    if not ok: raise SystemExit('Check failed: '+str(what))
expected=set()
for row in data['files']:
    path=Path(row['path'])
    source=p/'upstream'/path
    b=source.read_bytes()
    check(hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()==row['sha'],source)
    check(bool(source.stat().st_mode&0o111)==(row['mode']=='100755'),source)
    if len(path.parts)>2 and (path.parts[2]=='skills' or (path.parts[1]=='regression-hunt' and path.parts[2] in ('docs','references','scripts','uv.lock','pyproject.toml'))):
        copy=p.joinpath(*path.parts[2:])
        check(copy.read_bytes()==b,copy)
        if copy.name=='SKILL.md': expected.add(copy.parent.name)
check({f.parent.name for f in (p/'skills').glob('*/SKILL.md')}==expected|{'move-to-master'},'exposed skills')
print('Verified',len(data['files']),'pinned files and',len(expected)+1,'skills at',data['revision'])
for cmd in ['codex','git','uv','python3.13']:
    print(cmd,shutil.which(cmd) or 'not on PATH (check your runtime manager)')
if shutil.which('git'):
    result=subprocess.run(['git','check-attr','-h'],capture_output=True)
    if b'--source' not in result.stdout+result.stderr: print('Snapshot support needs Git with check-attr --source')
