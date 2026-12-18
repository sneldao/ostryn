"""One-case audit service boundary for the Codegeist Forge adaptation.

The original Ostryn pipeline is batch-oriented. This module keeps the deterministic
engine intact while exposing a small per-case API surface that a Forge app or remote
service can call.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import datasource
from audit import Auditor, Case, CaseResult, load_cases
from intent import classify_texts
from vision import load_cache

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FIXTURE_DIR = REPO_ROOT / "fixtures" / "codegeist"
CONTRACT_VERSION = "2026-12-09.audit-receipt.v1"
ENGINE_VERSION = "0.2.0-codegeist"


class CaseNotFoundError(KeyError):
    pass


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text())


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def sha256_file(path: Path) -> tuple[str | None, int | None]:
    if not path.exists() or not path.is_file():
        return None, None
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            size += len(chunk)
            digest.update(chunk)
    return digest.hexdigest(), size


def evidence_file_details(evidence_id: str, metadata: dict[str, str]) -> dict[str, Any]:
    file_path = metadata.get("file_path") or ""
    full_path = (REPO_ROOT / "dataset" / file_path).resolve()
    dataset_root = (REPO_ROOT / "dataset").resolve()
    if dataset_root not in full_path.parents:
        return {"sha256": None, "bytes": None, "media_type": None}
    digest, size = sha256_file(full_path)
    media_type = {
        ".csv": "text/csv",
        ".json": "application/json",
        ".log": "text/plain",
        ".pdf": "application/pdf",
        ".png": "image/png",
        ".sql": "application/sql",
        ".txt": "text/plain",
    }.get(full_path.suffix, "application/octet-stream")
    return {
        "sha256": digest,
        "bytes": size,
        "media_type": media_type,
    }


def build_evidence_boundary(
    fixture_dir: Path,
    evidence_manifest: dict[str, dict[str, str]],
) -> dict[str, Any]:
    """Describe and fingerprint the complete synthetic workspace input bundle.

    The hash covers the control tables, evidence manifest, evidence object bytes,
    and curated demo metadata/caches. It does not include generated outputs.
    """
    input_files = {
        "dataset/deletion_requests.csv",
        "dataset/sample_deletion_requests.csv",
        "dataset/user_identities.csv",
        "dataset/user_audit_log.csv",
        "dataset/system_activity.csv",
        "dataset/deletion_rules.csv",
        "dataset/evidence_files.csv",
    }
    input_files.update(
        f"dataset/{item['file_path']}"
        for item in evidence_manifest.values()
        if item.get("file_path")
    )
    for name in ("fixture.json", "vision_cache.json", "not_applicable_case_ids.json"):
        path = fixture_dir / name
        if path.exists():
            input_files.add(str(path.relative_to(REPO_ROOT)))

    entries = []
    for rel_path in sorted(input_files):
        digest, size = sha256_file(REPO_ROOT / rel_path)
        entries.append({"path": rel_path, "sha256": digest, "bytes": size})
    origins = Counter(
        item.get("origin") or "unknown" for item in evidence_manifest.values()
    )
    media_types = Counter(
        Path(item.get("file_path") or "").suffix.lower() or "unknown"
        for item in evidence_manifest.values()
    )
    return {
        "source_type": "repository-packaged synthetic evidence workspace",
        "fictional_data": True,
        "input_file_count": len(entries),
        "evidence_item_count": len(evidence_manifest),
        "evidence_origins": dict(sorted(origins.items())),
        "evidence_media_types": dict(sorted(media_types.items())),
        "workspace_bundle_hash": sha256_text(canonical_json(entries)),
        "hash_scope": (
            "control tables, evidence manifest, evidence object bytes, and "
            "curated demo metadata/caches; generated outputs are excluded"
        ),
        "limitation": (
            "This fingerprint makes the demo workspace tamper-evident. It does "
            "not prove that the workspace represents a production tenant."
        ),
    }


class AuditService:
    """Initialize the deterministic auditor once and serve individual cases."""

    def __init__(
        self,
        *,
        fixture_dir: Path | None = None,
        offline: bool = True,
        source: str = "csv",
    ) -> None:
        datasource.init(source)
        self.fixture_dir = fixture_dir or DEFAULT_FIXTURE_DIR
        self.cases = load_cases("sample_deletion_requests.csv") + load_cases(
            "deletion_requests.csv"
        )
        self.by_id = {c.case_id: c for c in self.cases}
        if len(self.by_id) != len(self.cases):
            raise ValueError("duplicate case_id in loaded fixture cases")

        vision = _load_json(self.fixture_dir / "vision_cache.json", None)
        if vision is None:
            vision = load_cache()

        na_path = self.fixture_dir / "not_applicable_case_ids.json"
        if na_path.exists():
            not_applicable = set(json.loads(na_path.read_text()))
        else:
            intent = classify_texts(
                sorted({c.request_text for c in self.cases}), use_llm=not offline
            )
            not_applicable = {
                c.case_id
                for c in self.cases
                if intent.get(c.request_text, True) is False
            }

        self.auditor = Auditor(
            self.cases,
            vision=vision,
            not_applicable=not_applicable,
        )
        self.evidence_manifest = load_evidence_manifest()
        self.fixture_manifest = _load_json(self.fixture_dir / "fixture.json", {})
        self.evidence_boundary = build_evidence_boundary(
            self.fixture_dir,
            self.evidence_manifest,
        )
        # Map operator-facing request references (DSR-####-#### or the fictional
        # requester email) to internal case ids. Expected verdicts are never part
        # of the public fixture or the demo API.
        self.ref_to_case: dict[str, str] = {}
        for item in self.fixture_manifest.get("demo_cases", []):
            case_id = item.get("case_id")
            if case_id not in self.by_id:
                continue
            if item.get("request_ref"):
                self.ref_to_case[str(item["request_ref"]).strip().lower()] = case_id
            if item.get("requester_email"):
                self.ref_to_case[str(item["requester_email"]).strip().lower()] = case_id

    def resolve_request(self, ref: str) -> str:
        """Resolve a case id, DSR request ref, or demo requester email to a case id."""
        value = str(ref or "").strip()
        if not value:
            raise CaseNotFoundError(ref)
        if value in self.by_id:
            return value
        mapped = self.ref_to_case.get(value.lower())
        if mapped:
            return mapped
        raise CaseNotFoundError(ref)

    def audit_case(self, ref: str) -> dict[str, Any]:
        case_id = self.resolve_request(ref)
        case = self.by_id[case_id]
        return serialize_result(
            case,
            self.auditor.audit(case),
            self.evidence_manifest,
            self.evidence_boundary,
        )

    def demo_cases(self) -> list[dict[str, Any]]:
        cases = []
        for item in self.fixture_manifest.get("demo_cases", []):
            case_id = item.get("case_id")
            if case_id not in self.by_id:
                continue
            audit = self.audit_case(case_id)
            entry = {
                k: v
                for k, v in item.items()
                if k not in {"expected_status"}  # never expose seeded expectations
            }
            entry.update(
                {
                    "deletion_status": audit["deletion_status"],
                    "headline": audit["summary"]["headline"],
                    "finding_count": audit["summary"]["finding_count"],
                    "remediation_count": audit["summary"]["remediation_count"],
                    "verification_count": audit["summary"]["verification_count"],
                }
            )
            cases.append(entry)
        return cases


def load_evidence_manifest() -> dict[str, dict[str, str]]:
    path = REPO_ROOT / "dataset" / "evidence_files.csv"
    with path.open(newline="") as f:
        return {
            row["file_id"]: {
                "file_path": row["file_path"],
                "origin": row["origin"],
                "captured_at": row["captured_at"],
            }
            for row in csv.DictReader(f)
        }


def serialize_result(
    case: Case,
    result: CaseResult,
    evidence_manifest: dict[str, dict[str, str]] | None = None,
    evidence_boundary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    phase_counts = Counter(step["phase"] for step in result.steps)
    evidence_ids = sorted(
        {step["evidence_id"] for step in result.steps if step.get("evidence_id")}
    )
    systems = sorted({r.system_id for r in result.resources})
    finding_systems = sorted(
        {step["system_id"] for step in result.steps if step["phase"] == "FINDING"}
    )
    findings = phase_counts.get("FINDING", 0)
    remediations = phase_counts.get("REMEDIATION", 0)
    verifications = phase_counts.get("VERIFICATION", 0)

    if result.status == "COMPLETE":
        headline = "Evidence supports deletion completeness."
    elif result.status == "NOT_APPLICABLE":
        headline = "The request does not authorize deletion."
    else:
        headline = (
            f"{findings} evidence-backed finding(s) across {len(finding_systems)} system(s); "
            "remediation is required."
        )

    evidence = []
    for evidence_id in evidence_ids:
        metadata = (evidence_manifest or {}).get(evidence_id, {})
        evidence.append(
            {
                "evidence_id": evidence_id,
                **metadata,
                **evidence_file_details(evidence_id, metadata),
            }
        )

    resources = [
        {
            "resource_id": r.resource_id,
            "system_id": r.system_id,
            "category": r.category,
            "required_treatment": r.treatment,
            "compliant_at_audit_time": r.ok,
            "evidence_id": r.evidence_id,
        }
        for r in result.resources
    ]
    engine = {
        "name": "ostryn-deterministic-audit",
        "mode": "fixture-cache",
        "version": ENGINE_VERSION,
    }
    core = {
        "contract_version": CONTRACT_VERSION,
        "case_id": result.case_id,
        "deletion_status": result.status,
        "summary": {
            "headline": headline,
            "finding_count": findings,
            "remediation_count": remediations,
            "verification_count": verifications,
            "affected_systems": systems,
            "finding_systems": finding_systems,
            "evidence_ids": evidence_ids,
        },
        "request": {
            "reported_status": case.reported_status,
            "reported_at": case.reported_at,
            "audit_at": case.audit_at,
        },
        "assessment_scope": {
            "evidence_cutoff": case.audit_at,
            "evidence_cutoff_enforced": True,
            "checked_systems": systems,
            "evidence_item_count": len(evidence_ids),
            "workspace_bundle": {
                "source_type": (evidence_boundary or {}).get("source_type"),
                "fictional_data": (evidence_boundary or {}).get("fictional_data"),
                "input_file_count": (evidence_boundary or {}).get("input_file_count"),
                "workspace_bundle_hash": (evidence_boundary or {}).get(
                    "workspace_bundle_hash"
                ),
            },
            "limitation": (
                "The assessment covers records and recreation paths represented "
                "in the connected evidence bundle; it is not a claim about "
                "systems outside that evidence boundary."
            ),
        },
        "evidence": evidence,
        "subject": {
            "stable_reference": result.identity.user_id if result.identity else None,
            "identity_resolved": bool(result.identity and result.identity.user_id),
        },
        "steps": result.steps,
        "resources": resources,
        "engine": engine,
    }
    request_hash = sha256_text(
        canonical_json(
            {
                "case_id": case.case_id,
                "reported_status": case.reported_status,
                "reported_at": case.reported_at,
                "audit_at": case.audit_at,
            }
        )
    )
    evidence_bundle_hash = sha256_text(
        canonical_json(
            [
                {
                    "evidence_id": item["evidence_id"],
                    "sha256": item.get("sha256"),
                    "captured_at": item.get("captured_at"),
                }
                for item in evidence
            ]
        )
    )
    audit_hash = sha256_text(canonical_json(core))
    return {
        **core,
        "integrity": {
            "algorithm": "sha256-canonical-json-v1",
            "audit_hash": audit_hash,
            "request_hash": request_hash,
            "evidence_bundle_hash": evidence_bundle_hash,
            "canonicalization": "UTF-8 JSON, sorted object keys, compact separators",
        },
    }
