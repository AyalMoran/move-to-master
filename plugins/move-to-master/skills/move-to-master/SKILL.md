---
name: move-to-master
description: Assess, implement, verify or resume a forward-port of a client hotfix onto diverged master. Use for move to master, checkpoint status, execution history or a resume plan. Coordinates differential-review, variant-analysis, post-patch-validation and regression-hunt through a standalone local CLI.
---

# Move to Master v0.5

Use Python 3.9+ on Linux or macOS. Run the bundled scripts/move_to_master.py from the project using its absolute path. Below, MTM denotes that path. The CLI owns checkpoint decisions. Never execute stored recipes without reviewing them against current instructions.

## Start and resume

- Default to assessment. Port only on implementation requests. Verify an existing candidate without modifying it. For status, ledger or planning requests return the corresponding CLI report and stop. Resume actual work only within the requested scope.
- Read repository guidance. Inspect dirty, staged and untracked state. Preserve user work. Never clean, reset, stash, switch the user's checkout, publish, merge or modify master. Use isolated worktrees and separate build/output directories. Keep private data local.
- Run `python3 "$MTM" list`. Match issue, hotfix, target and candidate, resolving ambiguity before choosing. For new work use `python3 "$MTM" init "$RUN"`. Read plan.json and state.json in the indicated directory. Use one coordinator, atomic plan edits and no concurrent plan changes. Keep secrets out of metadata.
- Record plan.context with mode, phase, paths, blockers, contract and full revisions A (target before port), B (client before fix), C (client after fix), D (candidate based on A). Verify parent choice and series scope. Preserve original pins. Record dirty candidate identity using base, diff and untracked content. Refresh actual target, configuration, tools, device state and inputs before every reuse decision. Context alone does not invalidate steps.
- Model separate build, test, review and replay steps. See `python3 "$MTM" --help` for schema. Include full source closure, generated inputs, build options, SDK, relevant environment and tool identities. Track untracked sources, flags and submodules. Scope each fixture, harness, oracle and device reset to relevant tests. Use narrow absolute paths, separate outputs, no symlinks or mutable caches. Include relevant pins in facts. Watch target refs on integration steps. Broaden inputs or change facts.recheck when uncertain.
- Run status and resume with --json. Report reused, stale, blocked and runnable work. Skip only verified evidence. Resolve running workers before restart. For each ready step run begin, retain its token, execute the agreed task separately, verify fresh outputs and refresh facts. Run finish with the token, result and note. A baseline failure counts as pass only when the intended signature is confirmed. Changed inputs require a fresh attempt. Preserve logs per attempt. Update context after decisions. Replan after each completion.

## Collect and dispatch

For active work after init, run the CLI collect command per confirmed contiguous range. Use --before B --after C --target A and --phase assess, port or verify. Supply --candidate D for committed candidates. Use the actual target branch even for release-to-release work. Check returned pins against the intended revisions before proceeding. For a dirty candidate, collect baseline evidence only and review the working diff and untracked inputs separately with full relevant review. Never represent a commit as evidence for dirty changes.

Use the returned skills array to invoke only the selected bundled workflows in the stages below. Read each selected SKILL.md when its stage starts. Always inspect the actual diff and caller context. Add --high-risk for shared behavior, uncertain scope, policy changes, concurrency, lifecycle, ABI or other semantic risks, even for a one-line change. Recollect on new evidence. Explicitly requested reviews take precedence within the authorized phase. Always escalate verification with --regression for unexpected differences. If collection fails, report the gap and use full applicable review when pins are verified. Never run verification during assessment. Record selected, invoked, deferred and blocked skills separately.

Use the compact summary first, then inspect relevant full artifacts and Git objects. Share artifact paths across workers. A cache hit reuses only tree metadata. Include pins, policy flags and relevant artifact identities in checkpoint facts. Recheck refs before reporting.
## Forward-port decisions

1. Use $differential-review on B → C. Recover the invariant, original reproducer and valid control. Compare B → A for ownership, threading, ABI, flags and moved validation.
2. When selected, use $variant-analysis on the known cause in A. Verify reachability and the original symptom. Stop a redundant port if A already protects the invariant. Defer edits if the cause differs or evidence is inconclusive. In assess mode return the strategy and test plan. In verify mode still examine supplied D.
3. For port mode create an isolated candidate from A. Apply self-contained changes when contracts match, adapt moved interfaces or reimplement at the current owner. Exclude client-only exceptions. Add regression coverage. Review A → D with $differential-review.
4. Use $post-patch-validation on A → D with equivalent inputs. Check original failure, distinct same-cause case, valid boundaries, unrelated callers and suite. Select relevant sanitizers, mobile ABIs and OS versions.
5. When selected, use $regression-hunt on A → D. Require independent fresh replay of credible regressions where permitted. Classify intended, pre-existing, confirmed and unresolved differences. Never use discovery evidence as its own independent replay.

## Bundled upstream resolution

Use the pinned copies shipped in this plugin. Resolve the plugin root two levels above this SKILL.md. For each stage read upstream/plugins/<name>/skills/<name>/SKILL.md relative to the plugin root. Use that original directory for baseDir, sibling skills, referenced files and helpers. The skills directory exposes byte-identical copies to Codex. Never substitute a same-named global installation. The audit-context-building integration is included. Optional issue-writer is external.

Use the original stage instructions with the requested scope. Keep upstream campaign files and validation evidence outside the plugin, separate by run and attempt. Link those artifacts to the move-to-master ledger. The CLI controls reuse, not upstream verdicts. Preserve the upstream requirements for independent checks. If a tool, permission, runtime, agent or evidence is unavailable, mark that step blocked and report the gap. Do not imitate an unavailable upstream workflow or claim it ran. Claude-specific commands and workflows are not native Codex commands.

Recheck target drift, tested candidate and status before reporting. Never treat checkpoint completion alone as review approval. Return outcome, IDs, contract, strategy, skills used, executed versus reused results, artifacts, gaps, run ID and next action.
