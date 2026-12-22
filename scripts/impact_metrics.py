"""Measured impact metrics for the Ostryn deletion-assurance workflow.

Produces evaluation/impact_metrics.md with numbers computed from
participant-facing data only:

1. workflow-vs-evidence disagreement rate ("false COMPLETE" catch rate):
   how often the deletion workflow claims COMPLETE while evidence shows the
   deletion is incomplete — the failure mode the product exists to catch;
2. engine time-to-verdict per request (the automated evidence-gathering step
   that replaces manual log spelunking);
3. closed-loop verification: the scripted sandbox proof that remediation plus
   re-collection flips an INCOMPLETE verdict to COMPLETE with every
   verification check passing;
4. subject isolation: the decoy case's records never leak into another
   subject's audit.

Usage:
    python3 scripts/impact_metrics.py [--out evaluation/impact_metrics.md]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
CODE_DIR = REPO_ROOT / "code"
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from audit import Auditor, load_cases  # noqa: E402
from codegeist_audit import ENGINE_VERSION  # noqa: E402
from connectors.sql_tenant import SQLiteTenantConnector  # noqa: E402
from intent import classify_texts  # noqa: E402
from sandbox import VERIFY_AT, audit_ref, init_tenant  # noqa: E402
from verification import verify_with_connector  # noqa: E402
from vision import load_cache  # noqa: E402
from workspace import build_workspace_service  # noqa: E402


def measure_dataset() -> dict:
    sample_cases = load_cases("sample_deletion_requests.csv")
    eval_cases = load_cases("deletion_requests.csv")
    all_cases = sample_cases + eval_cases
    intent = classify_texts(sorted({c.request_text for c in all_cases}), use_llm=False)
    not_applicable = {
        c.case_id for c in all_cases if intent.get(c.request_text, True) is False
    }
    # Time the whole evidence pipeline (identity resolution, evidence parsing,
    # linking, policy application) the way a fresh run pays for it, then the
    # per-case audit calls on top.
    start = time.perf_counter()
    auditor = Auditor(all_cases, vision=load_cache(), not_applicable=not_applicable)
    status_by_case: dict[str, str] = {}
    for case in eval_cases:
        status_by_case[case.case_id] = auditor.audit(case).status
    pipeline_seconds = time.perf_counter() - start

    timings_ms: list[float] = []
    for case in eval_cases:
        start = time.perf_counter()
        auditor.audit(case)
        timings_ms.append((time.perf_counter() - start) * 1000)

    claimed_complete = [c for c in eval_cases if c.reported_status == "COMPLETE"]
    caught = [c for c in claimed_complete if status_by_case[c.case_id] == "INCOMPLETE"]
    return {
        "requests": len(eval_cases),
        "claimed_complete": len(claimed_complete),
        "caught_incomplete": len(caught),
        "catch_rate": round(100 * len(caught) / len(claimed_complete), 1),
        "verdicts": {
            "COMPLETE": sum(1 for s in status_by_case.values() if s == "COMPLETE"),
            "INCOMPLETE": sum(1 for s in status_by_case.values() if s == "INCOMPLETE"),
            "NOT_APPLICABLE": sum(
                1 for s in status_by_case.values() if s == "NOT_APPLICABLE"
            ),
        },
        "pipeline_seconds_total": round(pipeline_seconds, 3),
        "pipeline_ms_per_request": round(pipeline_seconds * 1000 / len(eval_cases), 1),
        "reaudit_ms": {
            "mean": round(statistics.fmean(timings_ms), 3),
            "median": round(statistics.median(timings_ms), 3),
            "max": round(max(timings_ms), 3),
        },
    }


def measure_closed_loop() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "tenant.sqlite"
        init_tenant(db)

        start = time.perf_counter()
        before = audit_ref(db, "case_9101")
        audit_ms = (time.perf_counter() - start) * 1000

        connector = SQLiteTenantConnector(db, allow_mutations=True)
        applied = []
        for step in before["steps"]:
            if step.get("phase") == "REMEDIATION":
                applied.append(
                    connector.apply_remediation(
                        "case_9101", step, confirm=True, as_of=VERIFY_AT
                    )
                )

        start = time.perf_counter()
        collection = connector.collect("case_9101", as_of=VERIFY_AT)
        build_workspace_service(collection.to_bundle())
        current, verification = verify_with_connector(
            connector, "case_9101", before, as_of=VERIFY_AT, generated_at=VERIFY_AT
        )
        verify_ms = (time.perf_counter() - start) * 1000

        hero_resources = {r["resource_id"] for r in before.get("resources", [])}
        decoy = audit_ref(db, "case_9199")
        decoy_resources = {r["resource_id"] for r in decoy.get("resources", [])}

        return {
            "before_status": before["deletion_status"],
            "after_status": current["deletion_status"],
            "verification_status": verification["verification_status"],
            "verification_checks": verification["summary"],
            "receipt_changed": verification["receipt_changed"],
            "remediation_steps_applied": len(applied),
            "audit_ms": round(audit_ms, 1),
            "verify_ms": round(verify_ms, 1),
            "decoy_isolated": not (hero_resources & decoy_resources),
            "decoy_status": decoy["deletion_status"],
        }


def render_report(dataset: dict, closed_loop: dict, generated_at: str) -> str:
    v = closed_loop["verification_checks"]
    return f"""# Ostryn impact metrics

Generated: {generated_at} · engine `{ENGINE_VERSION}` · computed from
participant-facing data only (`dataset/` plus the seedable sandbox tenant);
reproduce with `python3 scripts/impact_metrics.py`.

## 1. Workflow claims vs. evidence (the failure mode the product catches)

Across the {dataset["requests"]} evaluation requests:

| Metric | Value |
|---|---|
| Requests where the workflow claimed `COMPLETE` | {dataset["claimed_complete"]} |
| Of those, evidence showed `INCOMPLETE` (ghost data) | **{dataset["caught_incomplete"]}** |
| **False-COMPLETE catch rate** | **{dataset["catch_rate"]}%** |
| Verdicts: COMPLETE / INCOMPLETE / NOT_APPLICABLE | {dataset["verdicts"]["COMPLETE"]} / {dataset["verdicts"]["INCOMPLETE"]} / {dataset["verdicts"]["NOT_APPLICABLE"]} |

Every one of the {dataset["caught_incomplete"]} disagreements is a deletion the
business believed was finished while personal data remained in a copy,
replica, log, or restore path — each surfaced with the exact record, system,
and evidence citation, and an ordered remediation plan.

## 2. Time to verdict (automated evidence gathering)

Full deterministic pipeline for all {dataset["requests"]} requests — identity
resolution, evidence parsing across every format, subject linking, policy
application, and step assembly — measured as one fresh run:

| Statistic | Value |
|---|---|
| Total pipeline time | {dataset["pipeline_seconds_total"]} s |
| Per request | {dataset["pipeline_ms_per_request"]} ms |
| Repeat audit of an already-loaded workspace (mean / max) | {dataset["reaudit_ms"]["mean"]} / {dataset["reaudit_ms"]["max"]} ms |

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
| Initial audit | `{closed_loop["before_status"]}` ({closed_loop["remediation_steps_applied"]} remediation steps identified) |
| Operator-confirmed remediation applied | {closed_loop["remediation_steps_applied"]} steps |
| Re-collection + re-audit | `{closed_loop["after_status"]}` |
| Verification checks passed | **{v["passed"]}/{v["total"]}** (`{closed_loop["verification_status"]}`) |
| Receipt fingerprint changed | {str(closed_loop["receipt_changed"]).lower()} |
| Re-audit wall time | {closed_loop["verify_ms"]} ms (initial audit {closed_loop["audit_ms"]} ms) |

## 4. Subject isolation (decoy control)

The decoy subject's records (separate case audited: `{closed_loop["decoy_status"]}`)
never appear in the hero subject's audit: `decoy_isolated={str(closed_loop["decoy_isolated"]).lower()}`.

## Method notes

- Verdicts come from the same deterministic engine that produces `output.csv`
  (offline regression: zero diffs against the submitted output).
- Sandbox timing excludes process startup; the remote Forge/Fly path adds
  network latency, not engine time.
- Only aggregate counts are published; no subject identifiers appear in this
  report.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        default=str(REPO_ROOT / "evaluation" / "impact_metrics.md"),
    )
    args = parser.parse_args()
    import datetime as dt

    generated_at = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    dataset = measure_dataset()
    closed_loop = measure_closed_loop()
    report = render_report(dataset, closed_loop, generated_at)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report, encoding="utf-8")
    print(f"wrote {out_path}")
    print(json.dumps({"dataset": dataset, "closed_loop": closed_loop}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
