---
name: verification-before-completion
description: Use when about to claim work is complete, fixed, or passing, before reporting completion, committing, or creating pull requests - requires running fresh verification commands and confirming output before assertions.
---

# Verification before completion

Base each completion claim on fresh evidence from the version you are handing
off. Apply this gate before reporting readiness, committing, publishing, or
advancing past a checkpoint that depends on the work passing. Keep checks and
external actions within the task's authorization.

## Verification gate

1. **Identify.** Match each material claim to the smallest check that could
   disprove it or catch a plausible regression. Include required project checks
   and compare the deliverables with the agreed scope.
2. **Run.** Execute the complete check against the current working tree in the
   environment the claim concerns. After a relevant edit, rerun the affected
   checks on the final state.
3. **Read.** Wait for the check to finish. Read the full output, including stderr,
   the exit status, and any failures, warnings, or skips. Retrieve truncated
   output before relying on it.
4. **Verify.** Confirm the check exercised the intended behavior under the
   relevant conditions. A zero exit code can hide a filter that selected zero
   tests or a skipped scenario. Report failures with the observed evidence.
5. **Report.** Give the exact command and observed result for each material
   claim. State what remains unverified, why, and the check or action that
   would settle it. Finish once the applicable checks pass and the agreed
   completion conditions are met.

## Status and evidence

| Status | Evidence to report |
|---|---|
| Prepared | The deliverable exists at the intended revision or in the intended working tree. |
| Offline-tested | The relevant local checks ran and their output supports the stated scope. |
| Reviewed | The required review covered the revision being reported and its findings were resolved as required. |
| Published | The destination confirms receipt of the intended version. |
| Integrated | The target branch or environment confirms it incorporated the intended change. |

Report each status only as supported. Source inspection can establish content
and configuration properties. A runtime or network claim requires an observed
run against the relevant runtime or endpoint. If access or authorization blocks
that check, name the missing evidence and how it can be obtained.

## Regression and delegated work

- **RED to GREEN.** Run the focused regression check against the pre-fix
  behavior and confirm it fails for the expected reason. Run it again with the
  fix in place and confirm the same check passes. If the pre-fix run is
  unavailable, report the missing RED evidence.
- **Delegated changes.** Inspect the actual working-tree status and diff against
  the intended base, including new files. Compare the changes with the brief,
  independently run the relevant checks on that revision, and read the results
  before reporting completion or using the changes.

## Common shortcuts

| Shortcut | Action |
|---|---|
| The tests passed before a small follow-up edit. | Run the smallest affected checks again. |
| The linter passed, so the build should succeed. | Run the build when build success is part of the claim. |
| The configuration parses, so the service works. | Check the actual runtime or report the scope of the offline evidence. |
| An agent reported success. | Verify the delivered diff and run the check yourself. |
| “Ready” is only a status update. | Apply the same gate to any wording that implies completion. |

## Source

Inspired by the Superpowers v7.1.0 skill.
[Upstream verification-before-completion](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/verification-before-completion/SKILL.md)
