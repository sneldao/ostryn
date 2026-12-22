"""Judge-supplied evidence workspaces for the Codegeist audit service.

A workspace is a self-contained bundle: control tables (deletion requests,
identities, identity audit log, system activity, deletion rules, evidence
manifest) plus evidence file bytes. It is parsed into a `WorkspaceSource`
datasource and audited by the same deterministic engine that serves the
packaged demo, so a judge-authored case runs end-to-end with no engine changes
and no fixture coupling.

Bundle format (JSON):
    {
      "tables": {
        "deletion_requests": [ {case_id, email, requested_at, reported_status,
                                reported_at, audit_at, request_text}, ... ],
        "user_identities":    [ {user_id, name, email, phone, email_hash,
                                 updated_at}, ... ],
        "user_audit_log":     [ {audit_id, user_id, event_time, field_name,
                                 old_value, new_value}, ... ],
        "system_activity":    [ {activity_id, event_time, event_type,
                                 source_system, target_system, resource_id,
                                 reported_result, details}, ... ],
        "deletion_rules":     [ {rule_id, data_category, condition,
                                 required_action}, ... ],
        "evidence_files":     [ {file_id, file_path, origin, captured_at}, ... ]
      },
      "files": { "<file_path from evidence_files.csv>": "utf-8 text" }
   `

Text evidence only (csv/json/log/sql/txt). PDFs and PNGs are accepted in the
packaged workspace because they need the vision tier and binary handling; the
upload path is deliberately text-scoped so a judge bundle is auditable by hand.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import datasource
from codegeist_audit import (
    AuditService,
    canonical_json,
    sha256_text,
)

WORKSPACE_TABLES = (
    "deletion_requests",
    "user_identities",
    "user_audit_log",
    "system_activity",
    "deletion_rules",
    "evidence_files",
)

REQUIRED_COLUMNS = {
    "deletion_requests": {
        "case_id",
        "email",
        "requested_at",
        "reported_status",
        "reported_at",
        "audit_at",
        "request_text",
    },
    "user_identities": {
        "user_id",
        "name",
        "email",
        "phone",
        "email_hash",
        "updated_at",
    },
    "user_audit_log": {
        "audit_id",
        "user_id",
        "event_time",
        "field_name",
        "old_value",
        "new_value",
    },
    "system_activity": {
        "activity_id",
        "event_time",
        "event_type",
        "source_system",
        "target_system",
        "resource_id",
        "reported_result",
        "details",
    },
    "deletion_rules": {"rule_id", "data_category", "condition", "required_action"},
    "evidence_files": {"file_id", "file_path", "origin", "captured_at"},
}

MAX_TABLE_ROWS = 5_000
MAX_FILE_BYTES = 512 * 1024
MAX_FILES = 200
TEXT_SUFFIXES = {".csv", ".json", ".log", ".sql", ".txt"}


class WorkspaceError(ValueError):
    pass


def _norm_table(rows: Any, table: str) -> list[dict[str, str]]:
    # user_audit_log may legitimately be empty in a minimal workspace
    if table == "user_audit_log" and rows == []:
        return []
    if not isinstance(rows, list) or not rows:
        raise WorkspaceError(
            f"table '{table}' must be a non-empty array of row objects "
            f"(required columns: {sorted(REQUIRED_COLUMNS[table])}); "
            "start from fixtures/codegeist/workspace_template.json"
        )
    if len(rows) > MAX_TABLE_ROWS:
        raise WorkspaceError(f"table '{table}' exceeds {MAX_TABLE_ROWS} rows")
    required = REQUIRED_COLUMNS[table]
    out: list[dict[str, str]] = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            raise WorkspaceError(f"table '{table}' row {i} is not an object")
        missing = required - {str(k) for k in row}
        if missing:
            raise WorkspaceError(
                f"table '{table}' row {i} missing columns: {sorted(missing)}"
            )
        out.append({k: "" if v is None else str(v) for k, v in row.items()})
    return out


def parse_workspace_bundle(
    payload: Any,
) -> tuple[dict[str, list[dict[str, str]]], dict[str, bytes]]:
    """Validate and normalize a judge-supplied bundle into tables + file bytes."""
    if not isinstance(payload, dict):
        raise WorkspaceError("workspace bundle must be a JSON object")
    tables_in = payload.get("tables")
    files_in = payload.get("files")
    if not isinstance(tables_in, dict) or not isinstance(files_in, dict):
        raise WorkspaceError("bundle requires 'tables' and 'files' objects")

    tables: dict[str, list[dict[str, str]]] = {}
    for table in WORKSPACE_TABLES:
        tables[table] = _norm_table(tables_in.get(table), table)

    files: dict[str, bytes] = {}
    if len(files_in) > MAX_FILES:
        raise WorkspaceError(f"more than {MAX_FILES} evidence files")
    for rel_path, content in files_in.items():
        path = str(rel_path)
        suffix = Path(path).suffix.lower()
        if suffix not in TEXT_SUFFIXES:
            raise WorkspaceError(
                f"evidence file '{path}': only text formats supported "
                f"({', '.join(sorted(TEXT_SUFFIXES))})"
            )
        if not isinstance(content, str):
            raise WorkspaceError(f"evidence file '{path}' must be a text string")
        blob = content.encode("utf-8")
        if len(blob) > MAX_FILE_BYTES:
            raise WorkspaceError(
                f"evidence file '{path}' exceeds {MAX_FILE_BYTES} bytes"
            )
        files[path] = blob

    # every manifest row must point at a supplied file
    for row in tables["evidence_files"]:
        fp = row.get("file_path", "")
        if fp not in files:
            raise WorkspaceError(
                f"evidence manifest row '{row.get('file_id')}' references "
                f"'{fp}' which is not in bundle files"
            )
    # and every supplied file should be referenced by the manifest
    orphans = set(files) - {r.get("file_path", "") for r in tables["evidence_files"]}
    if orphans:
        raise WorkspaceError(
            f"bundle files not referenced by evidence_files manifest: {sorted(orphans)}"
        )
    return tables, files


def workspace_fingerprint(tables: dict, files: dict[str, bytes]) -> dict[str, Any]:
    """Canonical hash over the workspace bundle (tables + file bytes)."""
    entries = []
    for table in WORKSPACE_TABLES:
        entries.append(
            {
                "kind": "table",
                "name": table,
                "rows": len(tables.get(table, [])),
                "sha256": sha256_text(canonical_json(tables.get(table, []))),
            }
        )
    for rel_path in sorted(files):
        entries.append(
            {
                "kind": "file",
                "name": rel_path,
                "bytes": len(files[rel_path]),
                "sha256": hashlib.sha256(files[rel_path]).hexdigest(),
            }
        )
    return {
        "workspace_bundle_hash": sha256_text(canonical_json(entries)),
        "input_file_count": len(files),
        "table_row_counts": {t: len(tables.get(t, [])) for t in WORKSPACE_TABLES},
    }


class WorkspaceAuditService(AuditService):
    """AuditService bound to a judge-supplied workspace instead of the packaged
    dataset. The deterministic engine, contract, and receipt hashing are shared;
    only the datasource and policy table are workspace-scoped."""

    def __init__(self, tables: dict, files: dict[str, bytes]) -> None:
        source = datasource.WorkspaceSource(tables, files)
        previous = datasource.src.impl
        datasource.use_workspace(source)
        try:
            # rules are loaded from the workspace's deletion_rules table
            from audit import Auditor, category_of, load_cases, load_rules

            rules = load_rules()
            if not rules:
                raise WorkspaceError(
                    "workspace deletion_rules table is empty; add one row per "
                    "data_category in your evidence (data_category, required_action)"
                )
            self.fixture_dir = None
            self.cases = load_cases("deletion_requests")
            self.by_id = {c.case_id: c for c in self.cases}
            if len(self.by_id) != len(self.cases):
                raise WorkspaceError("duplicate case_id in workspace deletion_requests")
            # classify request intent from the workspace's own texts; the
            # rule-based prefilter (KEEP_RE) catches explicit non-deletion
            # requests without any LLM call.
            from intent import classify_texts

            intent = classify_texts(
                sorted({c.request_text for c in self.cases}), use_llm=False
            )
            not_applicable = {
                c.case_id
                for c in self.cases
                if intent.get(c.request_text, True) is False
            }
            self.auditor = Auditor(
                self.cases,
                vision={},
                not_applicable=not_applicable,
                rules=rules,
            )
            # Fail loudly instead of silently defaulting unknown categories to
            # DELETE: every category present in the workspace evidence must
            # have a deletion_rules row (DATA_FLOW/BACKUP_ARCHIVE treatments are
            # engine-implicit and need no row).
            implicit = {"DATA_FLOW", "BACKUP_ARCHIVE"}
            used = {
                category_of(rid, obs, self.auditor.worker_ops.get(rid, set()))
                for rid, obs in self.auditor.by_rid.items()
            }
            missing = sorted(used - set(rules) - implicit)
            if missing:
                raise WorkspaceError(
                    "deletion_rules has no row for data_categories present in "
                    f"the workspace evidence: {missing}; add one row per "
                    "category (data_category, required_action) and retry"
                )
            self.rules = rules
            self.auditor.rules = rules
            self.files = files
            self.evidence_manifest = {
                row["file_id"]: {
                    "file_path": row.get("file_path", ""),
                    "origin": row.get("origin", ""),
                    "captured_at": row.get("captured_at", ""),
                }
                for row in tables.get("evidence_files", [])
                if row.get("file_id")
            }
            self.fixture_manifest = {}
            self.ref_to_case = {}
            self.fingerprint = workspace_fingerprint(tables, files)
            self.evidence_boundary = {
                "source_type": "judge-supplied evidence workspace",
                "fictional_data": False,
                **self.fingerprint,
                "hash_scope": (
                    "workspace control tables and evidence file bytes; "
                    "generated outputs are excluded"
                ),
                "limitation": (
                    "The assessment covers records and recreation paths represented "
                    "in the supplied workspace; it is not a claim about systems "
                    "outside that evidence boundary."
                ),
            }
        finally:
            datasource.src.impl = previous

    def audit_case(self, ref: str) -> dict[str, Any]:
        result = super().audit_case(ref)
        # evidence_file_details hashes from the packaged dataset directory;
        # workspace evidence must be hashed from the supplied bundle instead.
        for item in result.get("evidence", []):
            blob = self.files.get(item.get("file_path", ""))
            if blob is not None:
                item["sha256"] = hashlib.sha256(blob).hexdigest()
                item["bytes"] = len(blob)
            else:
                item["sha256"] = None
                item["bytes"] = None
        result["assessment_scope"]["workspace_bundle"] = {
            "source_type": self.evidence_boundary["source_type"],
            "fictional_data": False,
            "workspace_bundle_hash": self.fingerprint["workspace_bundle_hash"],
        }
        result["integrity"]["workspace_bundle_hash"] = self.fingerprint[
            "workspace_bundle_hash"
        ]
        # coverage matrix: systems present in the workspace evidence vs the
        # full set of systems the engine recognizes. Unchecked = no evidence
        # in the workspace; the boundary statement covers both.
        from evidence import PREFIX_SYSTEM

        observed = set(result["assessment_scope"].get("checked_systems") or [])
        all_systems = set(PREFIX_SYSTEM.values())
        result["assessment_scope"]["coverage"] = {
            "checked": sorted(observed),
            "not_checked": sorted(all_systems - observed),
            "note": (
                "checked = systems with evidence in the supplied workspace; "
                "not_checked = systems with no evidence supplied, so no "
                "assurance is claimed for them"
            ),
        }
        return result


def build_workspace_service(payload: Any) -> WorkspaceAuditService:
    tables, files = parse_workspace_bundle(payload)
    return WorkspaceAuditService(tables, files)
