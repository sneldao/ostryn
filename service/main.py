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

from .forge_auth import (
    ForgeAuthError,
    configured_app_ids,
    verify_forge_invocation_token,
)

CODE_DIR = Path(__file__).resolve().parents[1] / "code"
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from codegeist_audit import (  # noqa: E402
    CONTRACT_VERSION,
    ENGINE_VERSION,
    AuditService,
    CaseNotFoundError,
)
from verification import build_verification  # noqa: E402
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


class WorkspaceVerifyRequest(WorkspaceAuditRequest):
    """Re-collect/re-audit a workspace and verify against a prior receipt."""

    previous_audit: dict[str, Any]


@lru_cache
def get_service() -> AuditService:
    return AuditService()


def get_workspace_service(bundle_json: str) -> WorkspaceAuditService:
    """Build a workspace service for one request only.

    Uploaded workspace bytes are not retained in a process-wide cache: each
    request is validated, audited, and released so tenant evidence cannot linger
    in memory between requests.
    """
    return build_workspace_service(json.loads(bundle_json))


def _workspace_from_request(request: WorkspaceAuditRequest) -> WorkspaceAuditService:
    try:
        return get_workspace_service(json.dumps(request.workspace, sort_keys=True))
    except WorkspaceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from None


def _truthy_env(name: str) -> bool:
    return os.environ.get(name, "").lower() in {"1", "true", "yes", "on"}


def strict_auth_required() -> bool:
    return _truthy_env("OSTRYN_REQUIRE_AUTH")


def fit_required() -> bool:
    return _truthy_env("OSTRYN_REQUIRE_FIT")


def _bearer_token(authorization: str | None) -> str | None:
    if not isinstance(authorization, str):
        return None
    prefix = "Bearer "
    if authorization.startswith(prefix):
        token = authorization[len(prefix) :].strip()
        return token or None
    return None


def _verify_fit_or_401(token: str) -> None:
    try:
        verify_forge_invocation_token(token)
    except ForgeAuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from None


def require_remote_auth(
    authorization: str | None = Header(default=None),
    x_ostryn_service_token: str | None = Header(default=None),
) -> None:
    """Authenticate a Forge Remote call.

    Preferred: verify the Atlassian-signed Forge Invocation Token (FIT) that the
    platform injects as a bearer token. ``OSTRYN_REQUIRE_FIT=true`` rejects any
    request without a valid FIT, including the legacy static token.

    Transitional/local fallback: compare the static service token when FIT is
    not required. A bearer token shaped like a JWT is always verified as a FIT
    (unless FIT checking is explicitly disabled with OSTRYN_VERIFY_FIT=false).
    """
    bearer = _bearer_token(authorization)
    if fit_required():
        if not bearer:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="missing Forge invocation token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        _verify_fit_or_401(bearer)
        return
    if (
        bearer
        and bearer.count(".") == 2
        and os.environ.get("OSTRYN_VERIFY_FIT", "true").lower()
        in {"1", "true", "yes", "on"}
    ):
        _verify_fit_or_401(bearer)
        return
    expected = os.environ.get("OSTRYN_CODEGEIST_TOKEN")
    if not expected:
        if strict_auth_required():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OSTRYN_CODEGEIST_TOKEN is required but not configured",
            )
        return
    service_token = (
        x_ostryn_service_token if isinstance(x_ostryn_service_token, str) else None
    )
    supplied = service_token or ""
    if not supplied and bearer:
        supplied = bearer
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
        "fit_required": fit_required(),
        "fit_audiences": list(configured_app_ids()),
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
    engine as the packaged demo. Nothing from the bundle is persisted or cached
    after the request completes.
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


@app.post("/v1/workspace/verify", dependencies=[Depends(require_remote_auth)])
def verify_workspace_audit(request: WorkspaceVerifyRequest) -> dict[str, Any]:
    """Re-audit a fresh workspace and verify every prior verification check."""
    ref = request.resolved_ref()
    if not ref:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="request_ref or case_id is required",
        )
    service = _workspace_from_request(request)
    try:
        current = service.audit_case(ref)
    except CaseNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"unknown deletion request in supplied workspace: {ref}",
        ) from None
    verification = build_verification(request.previous_audit, current)
    return {
        "contract_version": CONTRACT_VERSION,
        "verification": verification,
        "current_audit": current,
    }


FIXTURE_DIR = Path(__file__).resolve().parents[1] / "fixtures" / "codegeist"
WORKSPACE_EXAMPLES = {
    "incomplete": ("workspace_template.json", "case_9001"),
    "remediated": ("workspace_template_remediated.json", "case_9001"),
}


@app.get(
    "/v1/workspace/examples/{kind}",
    dependencies=[Depends(require_remote_auth)],
)
def workspace_example(kind: str) -> dict[str, Any]:
    """Return a built-in example workspace pair for the closed-loop demo."""
    entry = WORKSPACE_EXAMPLES.get(str(kind or "").strip().lower())
    if not entry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"unknown workspace example: {kind}",
        )
    filename, request_ref = entry
    path = FIXTURE_DIR / filename
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"workspace example {filename} is not packaged on this service",
        )
    return {
        "contract_version": CONTRACT_VERSION,
        "kind": kind,
        "request_ref": request_ref,
        "fictional_data": True,
        "workspace": json.loads(path.read_text()),
    }


@app.get("/v1/preflight", dependencies=[Depends(require_remote_auth)])
def preflight() -> dict[str, Any]:
    """Panel self-check: service reachable, evidence loaded, auth configured."""
    service = get_service()
    return {
        "ok": True,
        "contract_version": CONTRACT_VERSION,
        "engine_version": ENGINE_VERSION,
        "cases_loaded": len(service.cases),
        "demo_case_count": len(service.demo_cases()),
        "auth_configured": bool(os.environ.get("OSTRYN_CODEGEIST_TOKEN")),
        "strict_auth_required": strict_auth_required(),
        "fit_required": fit_required(),
        "evidence_boundary": service.evidence_boundary,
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
