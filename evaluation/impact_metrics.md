# Ostryn impact metrics

Generated: 2026-12-22T17:26:00Z · engine `0.2.0-codegeist` · computed from
participant-facing data only (`dataset/` plus the seedable sandbox tenant);
reproduce with `python3 scripts/impact_metrics.py`.

## 1. Workflow claims vs. evidence (the failure mode the product catches)

Across the 518 evaluation requests:

| Metric | Value |
|---|---|
| Requests where the workflow claimed `COMPLETE` | 254 |
| Of those, evidence showed `INCOMPLETE` (ghost data) | **163** |
| **False-COMPLETE catch rate** | **64.2%** |
| Verdicts: COMPLETE / INCOMPLETE / NOT_APPLICABLE | 153 / 355 / 10 |

Every one of the 163 disagreements is a deletion the
business believed was finished while personal data remained in a copy,
replica, log, or restore path — each surfaced with the exact record, system,
and evidence citation, and an ordered remediation plan.

## 2. Time to verdict (automated evidence gathering)

Full deterministic pipeline for all 518 requests — identity
resolution, evidence parsing across every format, subject linking, policy
application, and step assembly — measured as one fresh run:

| Statistic | Value |
|---|---|
| Total pipeline time | 0.593 s |
| Per request | 1.1 ms |
| Repeat audit of an already-loaded workspace (mean / max) | 0.027 / 0.098 ms |

*Estimate (labeled, not measured):* a human investigator reconstructing the
same evidence across primary stores, replicas, exports, search, support
attachments, logs, and backups typically needs tens of minutes to hours per
request; the engine replaces that gather-and-reconstruct step, not the
remediation itself.

## 3. Closed-loop verification (scripted proof)

Seedable sandbox tenant (`python3 code/sandbox.py demo`), same code path as a
connected customer source:

| Step | Result |
|---|---|
| Initial audit | `INCOMPLETE` (5 remediation steps identified) |
| Operator-confirmed remediation applied | 5 steps |
| Re-collection + re-audit | `COMPLETE` |
| Verification checks passed | **7/7** (`PASS`) |
| Receipt fingerprint changed | true |
| Re-audit wall time | 2.6 ms (initial audit 1.6 ms) |

## 4. Subject isolation (decoy control)

The decoy subject's records (separate case audited: `INCOMPLETE`)
never appear in the hero subject's audit: `decoy_isolated=true`.

## Method notes

- Verdicts come from the same deterministic engine that produces `output.csv`
  (offline regression: zero diffs against the submitted output).
- Sandbox timing excludes process startup; the remote Forge/Fly path adds
  network latency, not engine time.
- Only aggregate counts are published; no subject identifiers appear in this
  report.
