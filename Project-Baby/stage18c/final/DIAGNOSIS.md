# Final campaign: architectural diagnosis (Phase 1)

Written before any correction was run, from the code and the saved records. Code references are to the working tree at `d20e413`.

## Sources inspected, and sources not available

Inspected: `stage18`, `stage18b`, `stage18c` learners and harnesses; `stage18c/FIX_RECORD.md`, `DEVELOPMENT.md`, `campaign/REPORT.md`, `campaign/DIAGNOSIS.md`, `campaign/READINESS.md`, `diagnostic/REPORT.md`, `diagnostic/REPRODUCE.md`, `diagnostic/xvi/repro/REPRO_FINDINGS.md`, `recovered/b81cd13/` including `route-worklog.md`; Fable's earlier audit notes `stage18c/audit/AUDIT.md` and `AUDIT_2.md`; `stage14/ADOLESCENT_HANDOFF.md`; the saved development rows listed in `PLAN.md`.

**Not available on this machine:** Fable's three later diagnostic reviews (as the post-Fable campaign also found) and any document identified as Diesel's Core-XS architecture review (`Core-XS/` holds v1–v3 research reports, none attributed to Diesel). The failure mechanism is taken from the recovered records and the owner's brief; the Core-XS principle is taken from the brief.

## How the learner is built

V4 Pro (`learner_fix.Fixed`) is the seventeenth class in a single inheritance chain:

`Fixed → OpenTurnNoCleanHome → OpenFollowRetainedFastKinTurn → OpenFollowRetainedFastKin → Routed → Branching → Verified → Persisting → Planning → Sighted → Returning → Knowing → Settling → Testing → Learner → Learner`

| Layer | Code lines | What it added |
|---|---:|---|
| Stage XVIII `Persisting` (`stage18/learner.py`) | 682 | memories per world, doubt, search with a scratch memory and a side copy, false alarms, in-task switching, borrowing |
| Stage XVIII-b `Verified` (`stage18b/learner.py`) | 333 | established part (`core`) kept apart from unverified tasks (`pend`); task classification; establishment bar; retention for young memories |
| Stage XVIII-c `Branching` (`learner_branch.py`, with `learner.py`) | 140 | a disputed law in a mature memory is filed as a memory of its own |
| Routing (`learner_route.py`) | 468 | 28 switchable flags, 52 classes; V4 Pro turns on 7: follow, silent follow, turn margin, no-clean-home, retention for kin, fast kin switching, lead between kin |
| V4 Pro fix (`learner_fix.py`) | 47 | adoption lineage only where the search saw a mismatch |
| EvidenceRouting (`learner_campaign.py`) | 150 (file) | return to a contradicted young adoption is replaced by adoption; follow needs a distinguishing choice |

## The six responsibilities, and where each lives

| Responsibility | Where it lives | Coupled with |
|---|---|---|
| What Baby has established | `core[i]` (`stage18b/learner.py:59`), grown only by `_establish` (`:148`) | Clean. This is the one responsibility that is properly separated. |
| What she currently believes applies | `home`, and the *view* `worlds[i]`: established knowledge plus every unverified task replayed into one set of choice tables (`_add`, `stage18b/learner.py:216`) | The same view is the action policy, the evidence model and half of the classification reference (rows below). |
| What she is temporarily investigating | Only during a search: a scratch memory and a side copy of the memory left (`stage18/learner.py:668`, `:734`). Outside a search, provisional experience goes straight into the view. | At a false alarm the side copy *becomes* the belief (`stage18/learner.py:718`, `stage18b/learner.py:325–333`). |
| Which rule produced an action | **Not represented.** She acts from a fork of the view (`_take`, `stage18/learner.py:356`); the planner reads merged tables. The tracer had to reconstruct "view-only answer taken" after the fact. | — |
| What a failure contradicts | One fit number per memory (`observe`, `stage18/learner.py:541`, via `_predicts`, `:276`), scored against the view (`_judge`, `:267`) | A failed unverified guess and a failed established answer land in the same number. That number drives in-task switching (`_reconsider`, `:563`), doubt and search (`_stay_or_leave`, `:639`), and in V4 Pro following and fast kin switching (`learner_route.py:146–218`). |
| Which memory receives experience | At least seven routes, each with its own rule: settled `_add`; the ambiguous write (`stage18b/learner.py:291`); the false-alarm side copy; offered settlement (`:334–339`); adoption (`:345`); branching (`learner_branch.py:78`); following (`learner_route.py:238`); and retention, which carries entries across a departure (`learner_route.py:109`, `stage18b/learner.py:228`). | Classification judges a task against established knowledge **and** the view together (`stage18b/learner.py:110`), so the view's unverified answers count as "held". |

## Which couplings produced the diagnosed losses

All ten original-world losses (diagnostic report §2) pass through the same couplings:

1. **Entry.** A look-alike task enters the original memory's view, through the false-alarm side copy (self-certified: judged against a copy that already learned it) or ordinary `_add`. *Coupling: investigation becomes belief at a false alarm.* This one is an **implementation exception**: every other settlement already offers search tasks one at a time, judged before learning, and leaves out contradicting ones.
2. **Survival.** Retention rebuilds the view with those entries after a departure (8 of 10), or she simply ends settled there (2 of 10). *Coupling: unverified experience travels with the memory as part of its belief.*
3. **Displacement.** The view holds both the established answer and the look-alike answer; she acts on the look-alike one. *Coupling: belief = policy; established and unverified answers have equal standing in action.* This is **by design** ("She acts on established and unverified together", `stage18b/learner.py:8`).
4. **Penalty and 5. Amplification.** The failure lowers the whole memory's fit; the in-task switch rule moves her to an untested memory. *Coupling: what a failure contradicts is never separated from which rule acted.* Also **by design**: the quick switch outside learning is Stage XVIII's (`stage18/learner.py:580`).

So responsibilities 2–6 are coupled through one object, the view. Stage XVIII-b separated *what counts as knowledge* from *what is supposed*, but only for the purpose of establishment. For action, evidence, classification and transport between memories, the supposition still has the same authority as knowledge.

## The pattern of compensating mechanisms

Each layer since Stage XVIII-b was added to repair a measured side effect of the layer before it:

| Layer | Repaired | Measured cost it introduced |
|---|---|---|
| XVIII-c `Contextual` | false fact established in a mature memory (XVIII-b P6) | a changed law is thrown away when she leaves |
| `Branching` | the thrown-away changed law | Stage XVI A4 (old law returning): 0.764 against 0.85 |
| Routing (7 flags) | A4 (to ~0.91) | twin contamination (7 of 54), look-alike D cost, changed-rule return 0.917 → 0.85, the original-world losses |
| V4 Pro fix | twin contamination | (none new measured) |
| EvidenceRouting | cycle12, look-alike churn | 7 original-world losses (it removed V4 Pro's accidental clean-up) |
| Established-first / retry (rejected) | the losses | adaptation, D knowledge |

The routing layer was built by tuning about thirty variants on seeds 72001 and 72005, which are also its evaluation seeds (`recovered/.../route-worklog.md`). Retention's measured benefit when introduced was one return event on one seed (A4 .771 → .792 on 72001).

The simplest XVIII-c learner, `Branching`, passes every Stage XVIII-b comparison row, has no original-world loss in the 54-case look-alike panel, acts in the look-alike world at 0.80 (V4 Pro 0.58, EvidenceRouting 0.82), and scores 0.917–0.925 on changed-rule return (V4 Pro 0.85). It fails one requirement: Stage XVI A4.

## What this implies for the campaign

- Correction B removes an implementation exception, so it should *simplify*: one filing rule for every settlement.
- Narrow A cuts survival at its source without removing retention.
- The design-level couplings (3–5) are untouched by A and B. If losses remain after them, the remaining lever is correction C, which changes how evidence is attributed and so touches every switching decision.
