# Operator pilot protocol and simulated baseline

## Purpose

Measure the workflow outcome instead of asserting it: time-to-evidence,
false-COMPLETE catch rate, and time to verified closure. This file contains
(a) the protocol for a real design-partner session and (b) a clearly labelled
internal simulated baseline run on December 22, 2026.

## Protocol for a real operator session (target: 1–2 privacy/legal/support operators)

**Setup (not timed):** install the Forge app on the operator's test Jira site
from the install link; create one issue with `DSR-2026-0011` in the summary;
keep a stopwatch and a shared screen.

**Tasks (timed, think-aloud, no coaching):**

1. *First verdict:* from opening the issue, reach a verdict and state what
   still exists. Record time-to-first-verdict (target < 2 minutes).
2. *Evidence check:* point to the evidence that proves one finding and explain
   the evidence boundary in one sentence.
3. *Remediation:* create remediation work; open one work item and state its
   acceptance criterion.
4. *Closed loop:* load the remediated example workspace, re-run the audit, and
   state whether closure is now allowed. Record time-to-verified-closure and
   whether the operator trusts the PASS.
5. *Controls:* run `DSR-2026-0533` and state why it is `NOT_APPLICABLE`.

**Measures:** task success (yes/no), time per task, ease score (1–7), verbatim
quotes, any confusion or dead-end. Compare against the operator's current
manual process (time to gather evidence per request, whether a false
`COMPLETE` would have been caught).

**Output:** a short case study with method, n, measured times, and labelled
estimates. Do not publish a quote or customer name without written consent.

## Internal simulated baseline (n=1, operator = agent, not a design partner)

Run on 2026-12-22 on the development machine with the deterministic engine and
seedable sandbox. These timings measure the **automated** steps only; they do
not measure human comprehension and must not be presented as a customer pilot.

| Step | Wall time |
|---|---|
| Create seedable sandbox tenant (`code/sandbox.py init`) | 0.29 s |
| Collect live evidence + audit `case_9101` → `INCOMPLETE` | 0.17 s |
| Apply 5 remediation steps with explicit confirmation | 0.21 s |
| Re-collect, re-audit, verify → `COMPLETE`, 7/7 PASS | 0.19 s |
| End-to-end scripted proof (`code/sandbox.py demo`) | 0.22 s |
| Recompute a workspace receipt from evidence alone (`verify_workspace.py`) | 0.12 s |
| Full 518-request pipeline (`scripts/impact_metrics.py`) | 1.93 s total (~1.1 ms/request) |
| Python test suite (54 tests) | 5.48 s |
| Node test suite (9 tests) | 0.87 s |

**Measured outcomes (from `evaluation/impact_metrics.md`):**

- False-COMPLETE catch rate: **64.2%** (163 of 254 workflow `COMPLETE` claims
  contradicted by evidence across 518 requests).
- Verified closure: `INCOMPLETE → COMPLETE`, **7/7** verification checks pass
  on fresh evidence, receipt fingerprint changed, decoy subject isolated.
- Deterministic regression: 518-case offline run produces **0 diffs** against
  the submitted `output.csv`.

**What is still missing:** a human operator session (n≥1) with the protocol
above, and a real customer/design-partner quote or LOI. Until then, the Devpost
must keep calling the ROI math illustrative and the timings automated.
