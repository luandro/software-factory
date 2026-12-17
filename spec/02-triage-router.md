# 02 Triage router

Triage decides whether a machine-made item is real code work, a note, a duplicate or noise, so that only evidence-backed issues reach the expensive loops. Items written by people skip it.

## Responsibility

- **Owns:** the verdict on machine items (Sentry, maintenance cron, security scanners) and the investigation that supports it.
- **Does not own:** type, priority or any code change.

## Inputs

- The work item and its evidence.
- Recent releases and the files each changed (git history of the default branch).
- Open issues and incidents, to find duplicates.

## Decision rules

First match wins, walked in the order below ([part 12](12-policy-file.md)); missing evidence is checked before an issue is created. The weekly maintenance cap is applied earlier, at intake ([part 01](01-intake-and-sources.md)): findings over it wait for next week and never reach triage.

| Id | If | Then |
| --- | --- | --- |
| TR0 | Item written by a person | Skip triage |
| TR1 | Duplicate of an open incident or issue (same fingerprint or same root frame within 7 days) | Link to it, add the new evidence, close |
| TR5 | Maintenance finding without evidence | Drop and log |
| TR2 | No code involved: provider outage, config, expected noise | Write a note on the incident, no issue |
| TR3 | Code cause found, or evidence attached | Create the issue with the investigation attached |
| TR4 | Still unclear after one investigation | Create the issue marked needs-evidence; the spec loop must reproduce before building |

Security items never pass through TR1 to TR5 publicly: they go straight to the security track ([part 16](16-security-track.md)) after deduplication.

## Behaviour

1. Run deterministic checks first: duplicate fingerprint, known-noise list.
2. If no row matches yet, launch one investigation: a cheap read-only agent reads the stack trace, maps frames to files, checks which recent release touched them, and records facts, not a verdict.
3. Re-walk the table with the new facts. One investigation per item; a second is a Maestro decision.

## Outputs

`triage.done` with verdict and rule id, `triage.investigation` with the facts found, `triage.skipped` for TR0.

## Who does the work

Rules first. One cheap read-only investigator when needed, limited to 10 minutes and a small token budget. Before a priority exists, its cost is charged to the incoming item at the P3 default budget, and carried over to the issue the item becomes.

## People

Never directly. Needs-evidence issues appear in the daily digest as information.

## Never

- Create a code issue without evidence or a TR4 mark.
- Drop or close an item a person wrote.
- Let the investigator write anything other than facts to the ledger.

## Failure and recovery

Investigator timeout or provider error: the item falls through to TR4. Maestro is not involved unless the triage backlog exceeds its stuck limit.

## Dials

Duplicate window (7 days); known-noise patterns; investigation time and token limits. The maintenance cap is an intake dial.

## Acceptance fixtures

| Id | Given | Then |
| --- | --- | --- |
| TG1 | Sentry spike in a file changed by yesterday's release | TR3, issue with release and file attached |
| TG2 | Same fingerprint as an open incident | TR1, evidence added, no new issue |
| TG3 | Errors only from a provider's 503s | TR2, note on the incident |
| TG4 | Investigator times out | TR4, needs-evidence issue |
| TG5 | Finding with no diff or paths | TR5, dropped and logged |
| TG6 | Person-written issue | TR0, no investigation |
| TG7 | Same failure fingerprint (where, first difference, size) as an open work item | Attached to that item and its owner; no new triage |
| TG8 | Failure with a fingerprint not seen before | Triage runs; fingerprint stored on `triage.done` |

## Decisions

- The known-noise list lives in the policy file and changes only by a reviewed PR.
- TR2 notes are written to the Sentry issue only.
- Machine-reported failures (Sentry, CI, verifier, simulated user) are grouped by a deterministic fingerprint built from where they fail, the first point of difference and its size, never their text; only a new fingerprint starts triage (owner, 2026-12-14).
