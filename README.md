# Move to Master 0.4.0

An independent Codex marketplace containing one plugin. Assess, forward-port and verify a client hotfix on diverged master. The coordinator keeps the original 0.3.0 ledger CLI and existing checkpoint format. The four abbreviated companions from 0.3.0 have been removed.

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
