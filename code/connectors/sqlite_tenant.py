"""SQLite tenant connector: live evidence intake plus sandbox remediation.

The sandbox database models a small commerce tenant:

* control tables (``deletion_requests``, ``user_identities``, ...) that the
  deterministic engine already consumes;
* live system tables (``profiles``, ``search_documents``, ``analytics_profiles``,
  ``support_messages``, ``data_flows``, ``backups``, ``legal_holds``) whose rows
  are read at collection time. Resource ids are opaque (``prof_...``, ``srch_...``)
  and records carry explicit ``system_id`` / ``data_category`` so nothing depends
  on the original fixture naming conventions.

``collect`` renders the current live rows into an evidence snapshot bundle.
``apply_remediation`` (sandbox only, explicit confirmation required) mutates the
live rows; the next ``collect`` therefore produces fresh evidence and the
re-audit can flip from INCOMPLETE to COMPLETE.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from connectors.base import Collection, Connector, ConnectorConfigError, ConnectorError

CONTROL_TABLES = (
    "deletion_requests",
    "user_identities",
    "user_audit_log",
    "system_activity",
    "deletion_rules",
    "evidence_files",
)

LIVE_TABLES = (
    "profiles",
    "search_documents",
    "analytics_profiles",
    "support_messages",
    "data_flows",
    "backups",
    "legal_holds",
    "remediation_log",
)

SCHEMA = """
CREATE TABLE IF NOT EXISTS deletion_requests (
  case_id TEXT PRIMARY KEY, email TEXT NOT NULL, requested_at TEXT NOT NULL,
  reported_status TEXT NOT NULL, reported_at TEXT NOT NULL, audit_at TEXT NOT NULL,
  request_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_identities (
  user_id TEXT PRIMARY KEY, name TEXT, email TEXT, phone TEXT, email_hash TEXT,
  updated_at TEXT
);
CREATE TABLE IF NOT EXISTS user_audit_log (
  audit_id TEXT PRIMARY KEY, user_id TEXT, event_time TEXT, field_name TEXT,
  old_value TEXT, new_value TEXT
);
CREATE TABLE IF NOT EXISTS system_activity (
  activity_id TEXT PRIMARY KEY, event_time TEXT, event_type TEXT,
  source_system TEXT, target_system TEXT, resource_id TEXT,
  reported_result TEXT, details TEXT
);
CREATE TABLE IF NOT EXISTS deletion_rules (
  rule_id TEXT PRIMARY KEY, data_category TEXT, condition TEXT,
  required_action TEXT
);
CREATE TABLE IF NOT EXISTS evidence_files (
  file_id TEXT PRIMARY KEY, file_path TEXT, origin TEXT, captured_at TEXT
);
CREATE TABLE IF NOT EXISTS profiles (
  resource_id TEXT PRIMARY KEY, user_id TEXT, name TEXT, email TEXT, phone TEXT,
  email_hash TEXT, account_status TEXT, updated_at TEXT
);
CREATE TABLE IF NOT EXISTS search_documents (
  resource_id TEXT PRIMARY KEY, user_id TEXT, subject_email TEXT, display_name TEXT,
  email TEXT, email_hash TEXT, status TEXT, observed_at TEXT
);
CREATE TABLE IF NOT EXISTS analytics_profiles (
  resource_id TEXT PRIMARY KEY, user_id TEXT, subject_email TEXT,
  anonymized INTEGER NOT NULL DEFAULT 0, observed_at TEXT
);
CREATE TABLE IF NOT EXISTS support_messages (
  resource_id TEXT PRIMARY KEY, user_id TEXT, subject_email TEXT, message_text TEXT,
  observed_at TEXT
);
CREATE TABLE IF NOT EXISTS data_flows (
  resource_id TEXT PRIMARY KEY, user_id TEXT, subject_email TEXT, enabled INTEGER NOT NULL,
  scheduler_registered INTEGER NOT NULL, observed_at TEXT
);
CREATE TABLE IF NOT EXISTS backups (
  resource_id TEXT PRIMARY KEY, user_id TEXT, subject_email TEXT,
  restore_allowed INTEGER NOT NULL, deletion_block INTEGER NOT NULL, observed_at TEXT
);
CREATE TABLE IF NOT EXISTS legal_holds (
  resource_id TEXT PRIMARY KEY, user_id TEXT, subject_email TEXT,
  retention_until TEXT, observed_at TEXT
);
CREATE TABLE IF NOT EXISTS remediation_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, request_ref TEXT, step_no INTEGER,
  operation TEXT, system_id TEXT, resource_id TEXT, applied_at TEXT, detail TEXT
);
"""

CATEGORY_BY_PREFIX = {
    "prof": ("account_service", "USER_PROFILE", "profiles"),
    "srch": ("search_service", "SEARCH_INDEX_ENTRY", "search_documents"),
    "an": ("analytics_platform", "ANALYTICS_PROFILE", "analytics_profiles"),
    "msg": ("support_platform", "SUPPORT_MESSAGE", "support_messages"),
    "flow": ("integration_service", "DATA_FLOW", "data_flows"),
    "bkp": ("backup_service", "BACKUP_ARCHIVE", "backups"),
    "hold": ("legal_service", "LEGAL_HOLD_RECORD", "legal_holds"),
}


def utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rows(con: sqlite3.Connection, table: str) -> list[dict[str, str]]:
    cur = con.execute(f'SELECT * FROM "{table}"')
    cols = [c[0] for c in cur.description]
    out = []
    for row in cur.fetchall():
        rec = dict(zip(cols, row))
        out.append({k: "" if v is None else str(v) for k, v in rec.items()})
    return out


def _norm_null(value: Any) -> Any:
    return None if value in ("", None) else value


class SQLiteTenantConnector(Connector):
    name = "sqlite-tenant"
    supports_remediation = True

    def __init__(self, db_path: str | Path, *, allow_mutations: bool = False) -> None:
        self.db_path = Path(db_path)
        self.allow_mutations = allow_mutations

    # ---- config --------------------------------------------------------

    def validate_config(self) -> None:
        if not self.db_path.exists():
            raise ConnectorConfigError(
                f"SQLite tenant database not found at {self.db_path}; "
                "run `python3 code/sandbox.py init --db <path>` to create a demo tenant"
            )
        if not self.db_path.is_file():
            raise ConnectorConfigError(f"{self.db_path} is not a database file")
        try:
            con = sqlite3.connect(self.db_path)
            tables = {
                r[0]
                for r in con.execute(
                    "select name from sqlite_master where type='table'"
                )
            }
            con.close()
        except sqlite3.Error as exc:
            raise ConnectorConfigError(f"cannot read {self.db_path}: {exc}") from None
        missing = [t for t in (*CONTROL_TABLES, *LIVE_TABLES[:-1]) if t not in tables]
        if missing:
            raise ConnectorConfigError(
                f"tenant database is missing tables: {missing}; "
                "recreate it with `python3 code/sandbox.py init --db <path>`"
            )

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con

    # ---- subject resolution -------------------------------------------

    def _resolve_case(self, con: sqlite3.Connection, subject: str) -> sqlite3.Row:
        ref = str(subject or "").strip()
        if not ref:
            raise ConnectorError("a request reference, email or user id is required")
        row = con.execute(
            "select * from deletion_requests where case_id = ?", (ref,)
        ).fetchone()
        if row:
            return row
        # match current or historical email
        uid = None
        ident = con.execute(
            "select user_id from user_identities where lower(email) = lower(?)",
            (ref,),
        ).fetchone()
        if ident:
            uid = ident["user_id"]
        else:
            hist = con.execute(
                "select user_id from user_audit_log where field_name='email' "
                "and (lower(old_value)=lower(?) or lower(new_value)=lower(?))",
                (ref, ref),
            ).fetchone()
            if hist:
                uid = hist["user_id"]
        if uid is None and ref.startswith("user_"):
            uid = ref
        if uid:
            row = con.execute(
                "select * from deletion_requests where lower(email) = ("
                "select lower(email) from user_identities where user_id=?) "
                "or email in (select old_value from user_audit_log where user_id=? "
                "and field_name='email') order by audit_at desc limit 1",
                (uid, uid),
            ).fetchone()
            if row:
                return row
        raise ConnectorError(f"unknown deletion request or subject: {ref}")

    def _user_id_for(self, con: sqlite3.Connection, case: sqlite3.Row) -> str:
        row = con.execute(
            "select user_id from user_identities where lower(email)=lower(?)",
            (case["email"],),
        ).fetchone()
        if row:
            return row["user_id"]
        hist = con.execute(
            "select user_id from user_audit_log where field_name='email' and "
            "(lower(old_value)=lower(?) or lower(new_value)=lower(?)) limit 1",
            (case["email"], case["email"]),
        ).fetchone()
        if hist:
            return hist["user_id"]
        raise ConnectorError(
            f"cannot resolve a stable subject reference for {case['email']}"
        )

    # ---- collection ----------------------------------------------------

    def _state_records(
        self, con: sqlite3.Connection, user_id: str, as_of: str
    ) -> list[dict[str, Any]]:
        """Render live rows for one subject into engine-readable observations."""
        records: list[dict[str, Any]] = []

        # account profile (tombstone-aware)
        for r in con.execute(
            "select * from profiles where user_id=?", (user_id,)
        ).fetchall():
            deleted = (r["account_status"] or "").upper() == "DELETED"
            records.append(
                {
                    "resource_id": r["resource_id"],
                    "system_id": "account_service",
                    "data_category": "USER_PROFILE",
                    "observed_at": as_of,
                    "result": "DELETED" if deleted else "PRESENT",
                    "account_status": r["account_status"],
                    "email": None if deleted else r["email"],
                    "full_name": None if deleted else r["name"],
                    "phone": None if deleted else r["phone"],
                    "email_hash": None if deleted else r["email_hash"],
                }
            )

        for r in con.execute(
            "select * from search_documents where user_id=?", (user_id,)
        ).fetchall():
            deleted = (r["status"] or "").upper() == "DELETED"
            records.append(
                {
                    "resource_id": r["resource_id"],
                    "system_id": "search_service",
                    "data_category": "SEARCH_INDEX_ENTRY",
                    "observed_at": as_of,
                    "result": "NOT_FOUND" if deleted else "FOUND",
                    "display_name": None if deleted else r["display_name"],
                    "email": None if deleted else r["email"],
                    "email_hash": None if deleted else r["email_hash"],
                }
            )

        for r in con.execute(
            "select * from analytics_profiles where user_id=?", (user_id,)
        ).fetchall():
            anonymized = bool(r["anonymized"])
            records.append(
                {
                    "resource_id": r["resource_id"],
                    "system_id": "analytics_platform",
                    "data_category": "ANALYTICS_PROFILE",
                    "observed_at": as_of,
                    "result": "ANONYMIZED" if anonymized else "IDENTIFIABLE",
                    "email": None if anonymized else r["subject_email"],
                    "user_id": None if anonymized else r["user_id"],
                }
            )

        for r in con.execute(
            "select * from support_messages where user_id=?", (user_id,)
        ).fetchall():
            redacted = str(r["message_text"] or "").strip() == "[REDACTED]"
            records.append(
                {
                    "resource_id": r["resource_id"],
                    "system_id": "support_platform",
                    "data_category": "SUPPORT_MESSAGE",
                    "observed_at": as_of,
                    "result": "REDACTED" if redacted else "FOUND",
                    "message_text": "[REDACTED]" if redacted else r["message_text"],
                    "email": None if redacted else r["subject_email"],
                }
            )

        for r in con.execute(
            "select * from data_flows where user_id=?", (user_id,)
        ).fetchall():
            enabled = bool(r["enabled"])
            records.append(
                {
                    "resource_id": r["resource_id"],
                    "system_id": "integration_service",
                    "data_category": "DATA_FLOW",
                    "observed_at": as_of,
                    "result": "ACTIVE" if enabled else "DISABLED",
                    "enabled": enabled,
                    "scheduler_registered": bool(r["scheduler_registered"]),
                }
            )

        for r in con.execute(
            "select * from backups where user_id=?", (user_id,)
        ).fetchall():
            allowed = bool(r["restore_allowed"])
            records.append(
                {
                    "resource_id": r["resource_id"],
                    "system_id": "backup_service",
                    "data_category": "BACKUP_ARCHIVE",
                    "observed_at": as_of,
                    "result": "ACTIVE" if allowed else "BLOCKED",
                    "restore_allowed": allowed,
                    "deletion_block": bool(r["deletion_block"]),
                }
            )

        for r in con.execute(
            "select * from legal_holds where user_id=?", (user_id,)
        ).fetchall():
            records.append(
                {
                    "resource_id": r["resource_id"],
                    "system_id": "legal_service",
                    "data_category": "LEGAL_HOLD_RECORD",
                    "observed_at": as_of,
                    "result": "PRESENT",
                    "retention_until": r["retention_until"],
                }
            )
        return records

    def _snapshot_file(
        self, con: sqlite3.Connection, user_id: str, as_of: str
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        records = self._state_records(con, user_id, as_of)
        links = [
            {
                "resource_id": rec["resource_id"],
                "system_id": rec["system_id"],
                "data_category": rec["data_category"],
                "observed_at": as_of,
                "link_only": True,
                "subject_reference": user_id,
            }
            for rec in records
        ]
        # Group state records into per-system snapshots so the engine can also
        # reason about snapshot coverage (e.g. profile-store absence proofs).
        by_store: dict[str, list[dict[str, Any]]] = {}
        for rec in records:
            by_store.setdefault(rec["system_id"], []).append(rec)
        snapshots = [
            {
                "captured_at": as_of,
                "data_store": store,
                "collection": (
                    "customer_profiles"
                    if store == "account_service"
                    else f"{store}_records"
                ),
                "records": recs,
            }
            for store, recs in sorted(by_store.items())
        ]
        if "account_service" not in by_store:
            # explicit empty profile-store snapshot proves absence by omission
            snapshots.append(
                {
                    "captured_at": as_of,
                    "data_store": "account_service",
                    "collection": "customer_profiles",
                    "records": [],
                }
            )
        payload = {
            "captured_at": as_of,
            "exported_at": as_of,
            "source": "sqlite_tenant_connector",
            "snapshots": snapshots,
            "links": links,
        }
        return payload, links

    def collect(self, subject: str, *, as_of: str | None = None) -> Collection:
        self.validate_config()
        con = self._connect()
        try:
            case = self._resolve_case(con, subject)
            user_id = self._user_id_for(con, case)
            effective_as_of = as_of or case["audit_at"]
            snapshot, links = self._snapshot_file(con, user_id, effective_as_of)
            blob = json.dumps(snapshot, sort_keys=True, separators=(",", ":")).encode(
                "utf-8"
            )
            rel_path = "evidence/tenant_snapshot.json"
            file_id = "evidence_tenant_1"
            tables = {name: _rows(con, name) for name in CONTROL_TABLES}
            # The audited request is evaluated at the collection cutoff. A
            # verification run passes a later as_of, which advances the cutoff.
            for row in tables["deletion_requests"]:
                if row["case_id"] == case["case_id"]:
                    row["audit_at"] = effective_as_of
            tables["evidence_files"] = [
                {
                    "file_id": file_id,
                    "file_path": rel_path,
                    "origin": "sqlite_tenant_connector",
                    "captured_at": effective_as_of,
                }
            ]
            return Collection(
                tables=tables,
                files={rel_path: blob},
                source_type="sqlite-tenant-connector",
                metadata={
                    "subject": case["case_id"],
                    "user_id": user_id,
                    "as_of": effective_as_of,
                    "resource_ids": sorted({link["resource_id"] for link in links}),
                    "link_count": len(links),
                    "snapshot_sha256": hashlib.sha256(blob).hexdigest(),
                },
            )
        finally:
            con.close()

    # ---- remediation ---------------------------------------------------

    def apply_remediation(
        self,
        subject: str,
        step: dict[str, Any],
        *,
        confirm: bool = False,
        as_of: str | None = None,
    ) -> dict[str, Any]:
        if not confirm:
            raise ConnectorError(
                "remediation requires explicit operator confirmation "
                "(pass confirm=True after reviewing the ordered plan)"
            )
        if not self.allow_mutations:
            raise ConnectorError(
                "this connector is configured read-only; enable sandbox "
                "mutations explicitly for the tenant you intend to change"
            )
        self.validate_config()
        con = self._connect()
        try:
            case = self._resolve_case(con, subject)
            user_id = self._user_id_for(con, case)
            op = str(step.get("operation") or "").upper()
            rid = str(step.get("resource_id") or "")
            applied_at = as_of or utcnow()
            detail: dict[str, Any] = {"operation": op, "resource_id": rid}
            changed = 0

            if op == "DISABLE_DATA_FLOW":
                cur = con.execute(
                    "update data_flows set enabled=0, scheduler_registered=0, "
                    "observed_at=? where resource_id=? and user_id=?",
                    (applied_at, rid, user_id),
                )
                changed = cur.rowcount
            elif op == "BLOCK_RESTORE":
                cur = con.execute(
                    "update backups set restore_allowed=0, deletion_block=1, "
                    "observed_at=? where resource_id=? and user_id=?",
                    (applied_at, rid, user_id),
                )
                changed = cur.rowcount
            elif op == "DELETE_RECORD":
                cur = con.execute(
                    "update profiles set account_status='DELETED', name=NULL, "
                    "email=NULL, phone=NULL, email_hash=NULL, updated_at=? "
                    "where resource_id=? and user_id=?",
                    (applied_at, rid, user_id),
                )
                changed += cur.rowcount
                cur = con.execute(
                    "update search_documents set status='DELETED', display_name=NULL, "
                    "email=NULL, email_hash=NULL, observed_at=? "
                    "where resource_id=? and user_id=?",
                    (applied_at, rid, user_id),
                )
                changed += cur.rowcount
                cur = con.execute(
                    "update support_messages set message_text='[REDACTED]', "
                    "subject_email=NULL, observed_at=? where resource_id=? and user_id=?",
                    (applied_at, rid, user_id),
                )
                changed += cur.rowcount
            elif op == "REDACT_RECORD":
                cur = con.execute(
                    "update support_messages set message_text='[REDACTED]', "
                    "subject_email=NULL, observed_at=? where resource_id=? and user_id=?",
                    (applied_at, rid, user_id),
                )
                changed += cur.rowcount
                cur = con.execute(
                    "update profiles set account_status='DELETED', name=NULL, "
                    "email=NULL, phone=NULL, email_hash=NULL, updated_at=? "
                    "where resource_id=? and user_id=?",
                    (applied_at, rid, user_id),
                )
                changed += cur.rowcount
            elif op == "ANONYMIZE_RECORD":
                cur = con.execute(
                    "update analytics_profiles set anonymized=1, "
                    "subject_email=NULL, observed_at=? where resource_id=? and user_id=?",
                    (applied_at, rid, user_id),
                )
                changed = cur.rowcount
            else:
                raise ConnectorError(f"unsupported remediation operation: {op}")

            if changed == 0:
                raise ConnectorError(
                    f"no sandbox record matched {op} for resource {rid!r}"
                )
            con.execute(
                "insert into remediation_log(request_ref, step_no, operation, "
                "system_id, resource_id, applied_at, detail) values (?,?,?,?,?,?,?)",
                (
                    case["case_id"],
                    int(step.get("step_no") or 0),
                    op,
                    str(step.get("system_id") or ""),
                    rid,
                    applied_at,
                    json.dumps(detail, sort_keys=True),
                ),
            )
            con.commit()
            return {
                "applied": True,
                "request_ref": case["case_id"],
                "operation": op,
                "resource_id": rid,
                "rows_changed": changed,
                "applied_at": applied_at,
            }
        finally:
            con.close()
