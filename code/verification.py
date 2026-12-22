"""Closed-loop verification: compare a re-audit against the prior receipt.

A verification run re-collects evidence from the same source after remediation,
recomputes the audit, and checks every prior VERIFICATION step against the fresh
state. A pass requires the fresh evidence to show the required treatment for
each step and the new verdict to be COMPLETE (or NOT_APPLICABLE when that was
the prior outcome). The result carries a new receipt hash and fresh evidence
citations, so the operator can prove the state changed.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

OP_TO_TREATMENT = {
    "VERIFY_RECORD_ABSENT": "DELETE",
    "VERIFY_RECORD_PRESENT": "RETAIN",
    "VERIFY_RECORD_REDACTED": "REDACT",
    "VERIFY_RECORD_ANONYMIZED": "ANONYMIZE",
    "VERIFY_DATA_FLOW_DISABLED": "DISABLE",
    "VERIFY_RESTORE_BLOCKED": "BLOCK",
}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_verification(
    previous_audit: dict[str, Any],
    current_audit: dict[str, Any],
    *,
    generated_at: str | None = None,
) -> dict[str, Any]:
    """Compare the prior audit's verification checks with a fresh re-audit."""
    prev_steps = [
        step
        for step in previous_audit.get("steps", [])
        if step.get("phase") == "VERIFICATION"
    ]
    current_resources = {
        item.get("resource_id"): item for item in current_audit.get("resources", [])
    }
    current_steps = {
        (step.get("operation"), step.get("resource_id")): step
        for step in current_audit.get("steps", [])
    }
    checks: list[dict[str, Any]] = []
    for step in prev_steps:
        op = step.get("operation")
        rid = step.get("resource_id")
        resource = current_resources.get(rid)
        current_step = current_steps.get((op, rid))
        expected_treatment = OP_TO_TREATMENT.get(op)
        passed = bool(
            resource
            and resource.get("compliant_at_audit_time") is True
            and resource.get("required_treatment") == expected_treatment
            and resource.get("evidence_id")
        )
        checks.append(
            {
                "step_no": step.get("step_no"),
                "operation": op,
                "state": step.get("state"),
                "system_id": step.get("system_id"),
                "resource_id": rid,
                "passed": passed,
                "observed_state": (
                    current_step.get("state")
                    if current_step
                    else ("ABSENT_FROM_EVIDENCE" if resource is None else "UNVERIFIED")
                ),
                "current_compliant": (
                    resource.get("compliant_at_audit_time") if resource else None
                ),
                "evidence_id": (resource or {}).get("evidence_id") or "",
            }
        )

    previous_status = previous_audit.get("deletion_status")
    current_status = current_audit.get("deletion_status")
    if previous_status == "NOT_APPLICABLE":
        overall = current_status == "NOT_APPLICABLE" and not checks
    else:
        overall = (
            current_status == "COMPLETE"
            and bool(checks)
            and all(c["passed"] for c in checks)
        )
    failed = [c for c in checks if not c["passed"]]
    return {
        "verification_status": "PASS" if overall else "FAIL",
        "generated_at": generated_at or _now(),
        "compared_to": {
            "audit_hash": (previous_audit.get("integrity") or {}).get("audit_hash"),
            "deletion_status": previous_status,
            "audit_at": (previous_audit.get("request") or {}).get("audit_at"),
        },
        "current": {
            "audit_hash": (current_audit.get("integrity") or {}).get("audit_hash"),
            "deletion_status": current_status,
            "audit_at": (current_audit.get("request") or {}).get("audit_at"),
        },
        "receipt_changed": (previous_audit.get("integrity") or {}).get("audit_hash")
        != (current_audit.get("integrity") or {}).get("audit_hash"),
        "summary": {
            "total": len(checks),
            "passed": len(checks) - len(failed),
            "failed": len(failed),
        },
        "checks": checks,
    }


def verify_with_connector(
    connector,
    request_ref: str,
    previous_audit: dict[str, Any],
    *,
    as_of: str | None = None,
    generated_at: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Re-collect from a connector, re-audit, and compare to the prior receipt."""
    from workspace import build_workspace_service

    collection = connector.verify_state(request_ref, as_of=as_of)
    service = build_workspace_service(collection.to_bundle())
    current = service.audit_case(request_ref)
    verification = build_verification(
        previous_audit, current, generated_at=generated_at
    )
    verification["source"] = {
        "connector": connector.name,
        "source_type": collection.source_type,
        "as_of": collection.metadata.get("as_of"),
    }
    return current, verification
