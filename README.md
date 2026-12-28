# Move to Master 0.5.0

An independent Codex marketplace for assessing, porting and verifying hotfixes across branches. Version 0.5 extends the existing CLI and retains the checkpoint format.

## Install

From a permanent checkout or the extracted marketplace folder, run

```sh
python3 verify.py
codex plugin marketplace add "$PWD"
codex plugin add move-to-master@mtm-community
codex plugin list --marketplace mtm-community
```

For an already published fork, replace the local path with the GitHub owner/repository. Disable any previous move-to-master plugin to avoid ambiguous skill names. Start a new Codex session in the project and select this plugin's move-to-master skill.

> $move-to-master Assess the hotfix at <commit> against origin/master. Report the behavior contract and verification plan. Do not modify project files.

> $move-to-master Show the status and resume plan for <run-id>.

Ledger data stays in the repository's Git common directory under move-to-master-v2. Resume needs that directory and the original evidence. Keep project artifacts outside this marketplace.

## Requirements and limits

Use a Codex CLI with plugin marketplace support on macOS or Linux. For the full workflow provide uv, Python 3.13 or newer and Git with check-attr --source. The coordinator alone needs Python 3.9+. The validation helper declares Python 3.11+. Both upstream Python runtimes declare no third-party runtime packages. Project build tools, device access, optional analysis tools, developer test dependencies and runtime binaries are external. See each upstream README for details. verify.py checks file integrity and reports local tool paths. It does not install system software.

The upstream Claude commands, agents and JavaScript workflows ship as source. Codex does not automatically implement Claude's workflow runtime. The orchestrator reports unavailable features. The optional issue-writer reporting integration referenced by differential-review is absent from this upstream revision and is not bundled.

## Provenance

Original directories from [Trail of Bits skills](https://github.com/trailofbits/skills/tree/c8b882174a4a67ef0ff56ea9eb1f02fd62e764e5/plugins) are under plugins/move-to-master/upstream/plugins. They include differential-review, variant-analysis, post-patch-validation, regression-hunt (including six supporting skills), and audit-context-building. They retain their original files and modes. See [upstream license](plugins/move-to-master/upstream/LICENSE) (CC BY-SA 4.0), individual author credits and [file hashes](plugins/move-to-master/upstream.lock.json). No upstream edits. Separate byte-identical discovery copies expose skills to Codex and preserve the regression helpers' relative paths. Only the independent coordinator instructions changed. No endorsement by Trail of Bits is implied.

## Git evidence and adaptive reviews

From this marketplace checkout, try a local demonstration in a disposable clone.

```sh
mtm="$PWD/plugins/move-to-master/skills/move-to-master/scripts/move_to_master.py"
demo=$(mktemp -d)
git clone --quiet --no-hardlinks . "$demo/repo"
cd "$demo/repo" || exit 1
python3 "$mtm" init example
python3 "$mtm" collect example --before HEAD^ --after HEAD --target HEAD^
python3 "$mtm" collect example --before HEAD^ --after HEAD --target HEAD^ --phase verify --candidate HEAD --regression
```

Use one contiguous before/after pair per item. Refs resolve locally on each call. Supply the correct parent for merges. Collection requires connected history, uses committed trees only and never fetches explicitly. It records full pins, all source/target merge bases, changed paths, file modes, Git object IDs and exact path overlap. Renames count as deletion and addition. The first 30 paths per summary are shown. Use the returned local artifact paths for full details.

Each run shares checksummed comparisons under its git-evidence-v1 directory. Moving the target invalidates only comparisons involving that pin. Use --refresh to force recalculation. Treat the local cache as trusted private metadata. Checksums detect accidental corruption. Cache hits never approve ledger steps.

Codex reads the skills array and invokes the corresponding bundled instructions. Python never launches agents or executes recipes. Assessment and port start with differential review. Multiple changed paths, configuration extensions, overlap, empty deltas or --high-risk add variant analysis. Verification requires a committed candidate descended from the target and adds post-patch validation. Escalation or --regression adds independent regression review in verification. These are review heuristics. Path overlap alone cannot prove a conflict or behavioral equivalence.

Run python3 -m unittest test_collect and python3 verify.py from the marketplace root.
