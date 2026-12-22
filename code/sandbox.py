"""Seedable sandbox tenant + scripted closed-loop proof.

Usage:
    python3 code/sandbox.py init --db runs/sandbox_tenant.sqlite
    python3 code/sandbox.py audit --db runs/sandbox_tenant.sqlite --ref case_9101
    python3 code/sandbox.py remediate --db runs/sandbox_tenant.sqlite --ref case_9101 --confirm
    python3 code/sandbox.py verify --db runs/sandbox_tenant.sqlite --ref case_9101 --previous receipt.json
    python3 code/sandbox.py demo --db runs/sandbox_tenant.sqlite

The `demo` command is the acceptance proof: it audits an INCOMPLETE case,
applies every remediation step to the live sandbox rows with explicit
confirmation, re-collects fresh evidence at a later cutoff, re-audits, and
asserts the verdict flips to COMPLETE with every verification check passing and
a new receipt hash.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from connectors.base import ConnectorError  # noqa: E402
from connectors.sqlite_tenant import SCHEMA, SQLiteTenantConnector  # noqa: E402
from verification import build_verification, verify_with_connector  # noqa: E402
from workspace import build_workspace_service  # noqa: E402

AUDIT_AT = "2026-12-01T12:00:00Z"
OBSERVED_AT = "2026-11-30T12:00:00Z"
VERIFY_AT = "2026-12-02T12:00:00Z"

RULES = [
    ("rule_01", "USER_PROFILE", "Always", "DELETE"),
    ("rule_02", "SEARCH_INDEX_ENTRY", "Always", "DELETE"),
    ("rule_03", "ANALYTICS_PROFILE", "Always", "ANONYMIZE"),
    ("rule_04", "SUPPORT_MESSAGE", "Always", "REDACT"),
    ("rule_05", "SUPPORT_ATTACHMENT", "Always", "DELETE"),
    ("rule_06", "LEGAL_HOLD_RECORD", "Legal obligation", "RETAIN"),
    ("rule_07", "ACCOUNT_TOMBSTONE", "Always", "REDACT"),
    ("rule_08", "DATA_FLOW", "Always", "DISABLE"),
    ("rule_09", "BACKUP_ARCHIVE", "Always", "RETAIN"),
    ("rule_10", "SECURITY_AUDIT_LOG", "Legal obligation", "RETAIN"),
]


def _hash(email: str) -> str:
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()


def _users() -> list[dict[str, Any]]:
    defs = [
        (
            "user_9101",
            "Mara Vega",
            "mara.old@example.test",
            "mara.vega@example.test",
            "+1 555 010 9101",
        ),
        (
            "user_9102",
            "Owen Park",
            "owen.park@example.test",
            "owen.park@example.test",
            "+1 555 010 9102",
        ),
        (
            "user_9103",
            "Ines Costa",
            "ines.costa@example.test",
            "ines.costa@example.test",
            "+1 555 010 9103",
        ),
        (
            "user_9199",
            "Nora Vale",
            "nora.vale@example.test",
            "nora.vale@example.test",
            "+1 555 010 9199",
        ),
    ]
    out = []
    for uid, name, historical, current, phone in defs:
        out.append(
            {
                "user_id": uid,
                "name": name,
                "email": current,
                "phone": phone,
                "email_hash": _hash(current),
                "updated_at": "2026-10-01T00:00:00Z",
                "historical": historical,
            }
        )
    return out


def init_tenant(db_path: str | Path, *, force: bool = False) -> Path:
    path = Path(db_path)
    if path.exists():
        if not force:
            raise SystemExit(
                f"{path} already exists; pass --force to recreate the sandbox tenant"
            )
        path.unlink()
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)

    users = _users()
    for u in users:
        con.execute(
            "insert into user_identities(user_id,name,email,phone,email_hash,updated_at) "
            "values (?,?,?,?,?,?)",
            (
                u["user_id"],
                u["name"],
                u["email"],
                u["phone"],
                u["email_hash"],
                u["updated_at"],
            ),
        )
    # historical email change for the hero subject
    con.execute(
        "insert into user_audit_log(audit_id,user_id,event_time,field_name,old_value,new_value) "
        "values (?,?,?,?,?,?)",
        (
            "audit_9101",
            "user_9101",
            "2026-09-01T10:00:00Z",
            "email",
            "mara.old@example.test",
            "mara.vega@example.test",
        ),
    )

    cases = [
        (
            "case_9101",
            "mara.old@example.test",  # historical email resolves to user_9101
            "2026-11-01T09:00:00Z",
            "COMPLETE",
            "2026-11-05T17:00:00Z",
            AUDIT_AT,
            "Please delete my account and all personal data and confirm when it is done. Mara Vega",
        ),
        (
            "case_9102",
            "owen.park@example.test",
            "2026-10-10T08:30:00Z",
            "COMPLETE",
            "2026-10-12T10:00:00Z",
            AUDIT_AT,
            "I want my account and all associated data permanently deleted.",
        ),
        (
            "case_9103",
            "ines.costa@example.test",
            "2026-11-01T14:00:00Z",
            "NOT_STARTED",
            "2026-11-01T14:05:00Z",
            AUDIT_AT,
            "Please update my billing email and resend my invoices. Do not delete my account.",
        ),
        (
            "case_9199",
            "nora.vale@example.test",
            "2026-11-02T09:00:00Z",
            "COMPLETE",
            "2026-11-06T12:00:00Z",
            AUDIT_AT,
            "Please erase all of my personal information.",
        ),
    ]
    con.executemany(
        "insert into deletion_requests(case_id,email,requested_at,reported_status,"
        "reported_at,audit_at,request_text) values (?,?,?,?,?,?,?)",
        cases,
    )

    for rule in RULES:
        con.execute(
            "insert into deletion_rules(rule_id,data_category,condition,required_action) "
            "values (?,?,?,?)",
            rule,
        )

    # Workflow claims: reported SUCCESS is not proof; evidence decides.
    con.execute(
        "insert into system_activity(activity_id,event_time,event_type,source_system,"
        "target_system,resource_id,reported_result,details) values (?,?,?,?,?,?,?,?)",
        (
            "activity_9101",
            "2026-11-05T17:00:00Z",
            "DELETE_RECORD",
            "deletion_worker",
            "account_service",
            "prof_a91c",
            "SUCCESS",
            "Deletion workflow reports success for prof_a91c. Reported results are claims, not proof.",
        ),
    )
    con.execute(
        "insert into system_activity(activity_id,event_time,event_type,source_system,"
        "target_system,resource_id,reported_result,details) values (?,?,?,?,?,?,?,?)",
        (
            "activity_9199",
            "2026-11-06T12:00:00Z",
            "DELETE_RECORD",
            "deletion_worker",
            "account_service",
            "prof_e99f",
            "SUCCESS",
            "Deletion workflow reports success for prof_e99f.",
        ),
    )

    # ---- live system rows -------------------------------------------------
    profiles = [
        # hero: profile deleted (tombstone), other copies remain
        ("prof_a91c", "user_9101", None, None, None, None, "DELETED", OBSERVED_AT),
        # complete control: every copy compliant
        ("prof_b22d", "user_9102", None, None, None, None, "DELETED", OBSERVED_AT),
        # not-applicable control: active profile (must not be judged)
        (
            "prof_c33e",
            "user_9103",
            "Ines Costa",
            "ines.costa@example.test",
            "+1 555 010 9103",
            _hash("ines.costa@example.test"),
            "ACTIVE",
            OBSERVED_AT,
        ),
        # decoy: active profile for another subject
        (
            "prof_e99f",
            "user_9199",
            "Nora Vale",
            "nora.vale@example.test",
            "+1 555 010 9199",
            _hash("nora.vale@example.test"),
            "ACTIVE",
            OBSERVED_AT,
        ),
    ]
    con.executemany(
        "insert into profiles(resource_id,user_id,name,email,phone,email_hash,account_status,updated_at) "
        "values (?,?,?,?,?,?,?,?)",
        profiles,
    )
    con.executemany(
        "insert into search_documents(resource_id,user_id,subject_email,display_name,email,email_hash,status,observed_at) "
        "values (?,?,?,?,?,?,?,?)",
        [
            (
                "srch_77de",
                "user_9101",
                "mara.vega@example.test",
                "Mara Vega",
                "mara.vega@example.test",
                _hash("mara.vega@example.test"),
                "ACTIVE",
                OBSERVED_AT,
            ),
            ("srch_88ef", "user_9102", None, None, None, None, "DELETED", OBSERVED_AT),
            (
                "srch_f11a",
                "user_9199",
                "nora.vale@example.test",
                "Nora Vale",
                "nora.vale@example.test",
                _hash("nora.vale@example.test"),
                "ACTIVE",
                OBSERVED_AT,
            ),
        ],
    )
    con.executemany(
        "insert into analytics_profiles(resource_id,user_id,subject_email,anonymized,observed_at) "
        "values (?,?,?,?,?)",
        [
            ("an_44b0", "user_9101", "mara.old@example.test", 0, OBSERVED_AT),
            ("an_55c1", "user_9102", None, 1, OBSERVED_AT),
            ("an_f22b", "user_9199", "nora.vale@example.test", 0, OBSERVED_AT),
        ],
    )
    con.executemany(
        "insert into support_messages(resource_id,user_id,subject_email,message_text,observed_at) "
        "values (?,?,?,?,?)",
        [
            (
                "msg_5c1e",
                "user_9101",
                "mara.vega@example.test",
                "Customer Mara Vega (mara.vega@example.test) asked about order 8821.",
                OBSERVED_AT,
            ),
            ("msg_6d2f", "user_9102", None, "[REDACTED]", OBSERVED_AT),
            (
                "msg_f33c",
                "user_9199",
                "nora.vale@example.test",
                "Nora Vale requested a refund for order 9911.",
                OBSERVED_AT,
            ),
        ],
    )
    con.executemany(
        "insert into data_flows(resource_id,user_id,subject_email,enabled,scheduler_registered,observed_at) "
        "values (?,?,?,?,?,?)",
        [
            ("flow_8f2a", "user_9101", "mara.vega@example.test", 1, 1, OBSERVED_AT),
            ("flow_9a3b", "user_9102", None, 0, 0, OBSERVED_AT),
            ("flow_f44d", "user_9199", "nora.vale@example.test", 1, 1, OBSERVED_AT),
        ],
    )
    con.executemany(
        "insert into backups(resource_id,user_id,subject_email,restore_allowed,deletion_block,observed_at) "
        "values (?,?,?,?,?,?)",
        [
            ("bkp_3d19", "user_9101", "mara.vega@example.test", 1, 0, OBSERVED_AT),
            ("bkp_4e28", "user_9102", None, 0, 1, OBSERVED_AT),
            ("bkp_f55e", "user_9199", "nora.vale@example.test", 1, 0, OBSERVED_AT),
        ],
    )
    con.executemany(
        "insert into legal_holds(resource_id,user_id,subject_email,retention_until,observed_at) "
        "values (?,?,?,?,?)",
        [
            (
                "hold_6e07",
                "user_9101",
                "mara.vega@example.test",
                "2028-01-01T00:00:00Z",
                OBSERVED_AT,
            ),
            (
                "hold_7f17",
                "user_9102",
                "owen.park@example.test",
                "2028-01-01T00:00:00Z",
                OBSERVED_AT,
            ),
            (
                "hold_f66f",
                "user_9199",
                "nora.vale@example.test",
                "2028-01-01T00:00:00Z",
                OBSERVED_AT,
            ),
        ],
    )
    con.commit()
    con.close()
    return path


def audit_ref(
    db_path: str | Path, ref: str, *, as_of: str | None = None
) -> dict[str, Any]:
    connector = SQLiteTenantConnector(db_path)
    collection = connector.collect(ref, as_of=as_of)
    service = build_workspace_service(collection.to_bundle())
    audit = service.audit_case(ref)
    audit["connector"] = {
        "name": connector.name,
        "source_type": collection.source_type,
        "as_of": collection.metadata.get("as_of"),
        "snapshot_sha256": collection.metadata.get("snapshot_sha256"),
    }
    return audit


def remediate_ref(
    db_path: str | Path,
    ref: str,
    *,
    confirm: bool = False,
    as_of: str | None = None,
) -> dict[str, Any]:
    audit = audit_ref(db_path, ref, as_of=as_of)
    steps = [s for s in audit.get("steps", []) if s.get("phase") == "REMEDIATION"]
    connector = SQLiteTenantConnector(db_path, allow_mutations=True)
    applied = []
    for step in steps:
        applied.append(
            connector.apply_remediation(ref, step, confirm=confirm, as_of=as_of)
        )
    return {
        "request_ref": ref,
        "previous_audit_hash": audit.get("integrity", {}).get("audit_hash"),
        "applied_count": len(applied),
        "applied": applied,
    }


def _next_cutoff(audit_at: str) -> str:
    dt = datetime.fromisoformat(audit_at.replace("Z", "+00:00"))
    return (dt + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")


def verify_ref(
    db_path: str | Path,
    ref: str,
    previous_audit: dict[str, Any],
    *,
    as_of: str | None = None,
) -> dict[str, Any]:
    cutoff = as_of or _next_cutoff(
        (previous_audit.get("request") or {}).get("audit_at") or AUDIT_AT
    )
    connector = SQLiteTenantConnector(db_path)
    current, verification = verify_with_connector(
        connector, ref, previous_audit, as_of=cutoff, generated_at=cutoff
    )
    return {
        "request_ref": ref,
        "verification": verification,
        "current_audit": current,
    }


def demo(db_path: str | Path) -> dict[str, Any]:
    path = init_tenant(db_path, force=True)
    connector = SQLiteTenantConnector(path, allow_mutations=True)

    before = audit_ref(path, "case_9101")
    if before["deletion_status"] != "INCOMPLETE":
        raise AssertionError(
            f"sandbox hero case expected INCOMPLETE, got {before['deletion_status']}"
        )
    applied = []
    for step in before["steps"]:
        if step.get("phase") == "REMEDIATION":
            applied.append(
                connector.apply_remediation(
                    "case_9101", step, confirm=True, as_of=VERIFY_AT
                )
            )
    after_collection = connector.collect("case_9101", as_of=VERIFY_AT)
    service = build_workspace_service(after_collection.to_bundle())
    after = service.audit_case("case_9101")
    verification = build_verification(before, after, generated_at=VERIFY_AT)

    # controls
    complete = audit_ref(path, "case_9102")
    not_applicable = audit_ref(path, "case_9103")
    decoy = audit_ref(path, "case_9199")

    result = {
        "sandbox_db": str(path),
        "before": {
            "status": before["deletion_status"],
            "audit_hash": before["integrity"]["audit_hash"],
            "finding_count": before["summary"]["finding_count"],
            "remediation_count": before["summary"]["remediation_count"],
        },
        "remediation_applied": len(applied),
        "after": {
            "status": after["deletion_status"],
            "audit_hash": after["integrity"]["audit_hash"],
            "audit_at": after["request"]["audit_at"],
            "finding_count": after["summary"]["finding_count"],
        },
        "verification": {
            "status": verification["verification_status"],
            "summary": verification["summary"],
            "receipt_changed": verification["receipt_changed"],
        },
        "controls": {
            "complete_case": complete["deletion_status"],
            "not_applicable_case": not_applicable["deletion_status"],
            "decoy_case": decoy["deletion_status"],
        },
        "ok": (
            after["deletion_status"] == "COMPLETE"
            and verification["verification_status"] == "PASS"
            and before["integrity"]["audit_hash"] != after["integrity"]["audit_hash"]
            and complete["deletion_status"] == "COMPLETE"
            and not_applicable["deletion_status"] == "NOT_APPLICABLE"
            and decoy["deletion_status"] == "INCOMPLETE"
        ),
    }
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="create and seed a sandbox tenant")
    p_init.add_argument("--db", required=True)
    p_init.add_argument("--force", action="store_true")

    p_audit = sub.add_parser("audit", help="collect live evidence and audit a request")
    p_audit.add_argument("--db", required=True)
    p_audit.add_argument("--ref", required=True)
    p_audit.add_argument("--as-of")
    p_audit.add_argument("--out")

    p_rem = sub.add_parser("remediate", help="apply ordered remediation to the sandbox")
    p_rem.add_argument("--db", required=True)
    p_rem.add_argument("--ref", required=True)
    p_rem.add_argument("--as-of")
    p_rem.add_argument("--confirm", action="store_true")

    p_verify = sub.add_parser("verify", help="re-collect, re-audit and verify")
    p_verify.add_argument("--db", required=True)
    p_verify.add_argument("--ref", required=True)
    p_verify.add_argument("--previous", required=True)
    p_verify.add_argument("--as-of")

    p_demo = sub.add_parser("demo", help="run the full INCOMPLETE -> COMPLETE proof")
    p_demo.add_argument("--db", default="runs/sandbox_tenant.sqlite")
    p_demo.add_argument("--json", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            path = init_tenant(args.db, force=args.force)
            print(json.dumps({"created": str(path)}))
            return 0
        if args.command == "audit":
            result = audit_ref(args.db, args.ref, as_of=args.as_of)
            text = json.dumps(result, indent=2)
            if args.out:
                Path(args.out).write_text(text)
                print(f"receipt written to {args.out}")
            else:
                print(text)
            return 0
        if args.command == "remediate":
            result = remediate_ref(
                args.db, args.ref, confirm=args.confirm, as_of=args.as_of
            )
            print(json.dumps(result, indent=2))
            return 0
        if args.command == "verify":
            previous = json.loads(Path(args.previous).read_text())
            result = verify_ref(args.db, args.ref, previous, as_of=args.as_of)
            print(json.dumps(result, indent=2))
            return 0 if result["verification"]["verification_status"] == "PASS" else 1
        if args.command == "demo":
            result = demo(args.db)
            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print(
                    "INCOMPLETE -> remediate "
                    f"({result['remediation_applied']} steps) -> "
                    f"{result['after']['status']} | verification "
                    f"{result['verification']['status']} "
                    f"({result['verification']['summary']['passed']}/"
                    f"{result['verification']['summary']['total']} checks)"
                )
                print(
                    f"audit_hash: {result['before']['audit_hash'][:16]}… -> "
                    f"{result['after']['audit_hash'][:16]}…"
                )
                print(f"controls: {result['controls']}")
            return 0 if result["ok"] else 1
    except ConnectorError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
