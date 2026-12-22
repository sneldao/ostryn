"""HTTP boundary for the Ostryn Codegeist audit service."""

from __future__ import annotations

import hmac
import json
import os
import sys
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel

CODE_DIR = Path(__file__).resolve().parents[1] / "code"
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from codegeist_audit import (  # noqa: E402
    CONTRACT_VERSION,
    ENGINE_VERSION,
    AuditService,
    CaseNotFoundError,
)
from workspace import (  # noqa: E402
    WorkspaceError,
    WorkspaceAuditService,
    build_workspace_service,
    parse_workspace_bundle,
    workspace_fingerprint,
)


class AuditRequest(BaseModel):
    case_id: str | None = None
    request_ref: str | None = None
    issue_key: str | None = None

    def resolved_ref(self) -> str:
        return (self.request_ref or self.case_id or "").strip() or "missing"


class WorkspaceAuditRequest(BaseModel):
    """Audit a case inside a judge-supplied evidence workspace."""

    workspace: dict[str, Any]
    request_ref: str | None = None
    case_id: str | None = None

    def resolved_ref(self) -> str:
        return (self.request_ref or self.case_id or "").strip()


@lru_cache
def get_service() -> AuditService:
    return AuditService()


@lru_cache(maxsize=16)
def get_workspace_service(bundle_json: str) -> WorkspaceAuditService:
    """Cache workspace services by canonical bundle content so repeat audits of
    the same uploaded workspace do not re-ingest evidence."""
    return build_workspace_service(json.loads(bundle_json))


def _workspace_from_request(request: WorkspaceAuditRequest) -> WorkspaceAuditService:
    try:
        return get_workspace_service(json.dumps(request.workspace, sort_keys=True))
    except WorkspaceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from None


def strict_auth_required() -> bool:
    return os.environ.get("OSTRYN_REQUIRE_AUTH", "").lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def require_remote_auth(
    authorization: str | None = Header(default=None),
    x_ostryn_service_token: str | None = Header(default=None),
) -> None:
    expected = os.environ.get("OSTRYN_CODEGEIST_TOKEN")
    if not expected:
        if strict_auth_required():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OSTRYN_CODEGEIST_TOKEN is required but not configured",
            )
        return
    prefix = "Bearer "
    service_token = (
        x_ostryn_service_token if isinstance(x_ostryn_service_token, str) else None
    )
    auth_header = authorization if isinstance(authorization, str) else None
    supplied = service_token or ""
    if not supplied and auth_header and auth_header.startswith(prefix):
        supplied = auth_header[len(prefix) :]
    if not hmac.compare_digest(supplied, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid service token",
            headers={"WWW-Authenticate": "Bearer"},
        )


app = FastAPI(
    title="Ostryn deletion-audit service",
    version=ENGINE_VERSION,
    summary="Evidence-backed deletion audits for the Codegeist Forge app",
)


@app.middleware("http")
async def attach_request_id(request, call_next):
    response = await call_next(request)
    response.headers["x-request-id"] = uuid.uuid4().hex
    return response


@app.get("/healthz")
def healthz() -> dict[str, Any]:
    service = get_service()
    return {
        "ok": True,
        "cases_loaded": len(service.cases),
        "engine": "ostryn-deterministic-audit",
        "engine_version": ENGINE_VERSION,
        "contract_version": CONTRACT_VERSION,
        "auth_configured": bool(os.environ.get("OSTRYN_CODEGEIST_TOKEN")),
        "strict_auth_required": strict_auth_required(),
    }


@app.get("/v1/demo-cases", dependencies=[Depends(require_remote_auth)])
def list_demo_cases() -> dict[str, Any]:
    return {
        "contract_version": CONTRACT_VERSION,
        "demo_cases": get_service().demo_cases(),
        "fictional_data": True,
    }


@app.get("/v1/evidence-boundary", dependencies=[Depends(require_remote_auth)])
def get_evidence_boundary() -> dict[str, Any]:
    return {
        "contract_version": CONTRACT_VERSION,
        "evidence_boundary": get_service().evidence_boundary,
    }


@app.post("/v1/audits", dependencies=[Depends(require_remote_auth)])
def create_audit(request: AuditRequest) -> dict[str, Any]:
    ref = request.resolved_ref()
    try:
        return get_service().audit_case(ref)
    except CaseNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"unknown deletion request: {ref}",
        ) from None


@app.post("/v1/workspace/audit", dependencies=[Depends(require_remote_auth)])
def create_workspace_audit(request: WorkspaceAuditRequest) -> dict[str, Any]:
    """Audit one deletion request against a judge-supplied evidence workspace.

    The bundle is validated, fingerprinted, and audited by the same deterministic
    engine as the packaged demo. Nothing from the bundle is persisted beyond the
    in-process LRU cache.
    """
    ref = request.resolved_ref()
    if not ref:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="request_ref or case_id is required",
        )
    service = _workspace_from_request(request)
    try:
        return service.audit_case(ref)
    except CaseNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"unknown deletion request in supplied workspace: {ref}",
        ) from None


@app.post("/v1/workspace/validate", dependencies=[Depends(require_remote_auth)])
def validate_workspace(request: WorkspaceAuditRequest) -> dict[str, Any]:
    """Validate and fingerprint a workspace bundle without running an audit."""
    try:
        tables, files = parse_workspace_bundle(request.workspace)
    except WorkspaceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from None
    return {
        "contract_version": CONTRACT_VERSION,
        "ok": True,
        **workspace_fingerprint(tables, files),
    }


@app.get("/v1/audits/{case_id}", dependencies=[Depends(require_remote_auth)])
def get_audit(case_id: str) -> dict[str, Any]:
    try:
        return get_service().audit_case(case_id)
    except CaseNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"unknown deletion request: {case_id}",
        ) from None
