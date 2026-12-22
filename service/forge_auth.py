"""Forge Invocation Token (FIT) verification for Forge Remote requests.

Atlassian's Forge platform adds a short-lived FIT as a bearer token to every
remote invocation. The token is a JWT signed by Atlassian; a remote service can
verify it against Atlassian's public JWKS and check the issuer and audience
(the Forge app id) instead of trusting a long-lived static shared secret.

Legacy static-token support in ``service.main`` remains available for local
development and existing deployments, but production should set
``OSTRYN_REQUIRE_FIT=true`` so only verified Forge invocations are accepted.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Any, Iterable

import jwt
from jwt import PyJWKClient
from jwt.exceptions import InvalidTokenError, PyJWKClientError

# Manifest app.id plus the bare UUID form; both are accepted as FIT audiences.
DEFAULT_FORGE_APP_IDS = (
    "ari:cloud:ecosystem::app/382b4bcf-f2cf-4b5b-ac59-3e127033086a",
    "382b4bcf-f2cf-4b5b-ac59-3e127033086a",
)
FORGE_JWKS_URL = "https://forge.cdn.prod.atlassian-dev.net/.well-known/jwks.json"
FORGE_FIT_ISSUER = "forge/invocation-token"


class ForgeAuthError(Exception):
    """The supplied Forge Invocation Token is missing or not trustworthy."""


def configured_app_ids() -> tuple[str, ...]:
    raw = os.environ.get("OSTRYN_FORGE_APP_ID", "").strip()
    if not raw:
        return DEFAULT_FORGE_APP_IDS
    ids = tuple(item.strip() for item in raw.split(",") if item.strip())
    return ids or DEFAULT_FORGE_APP_IDS


@lru_cache(maxsize=1)
def _jwk_client(url: str = FORGE_JWKS_URL) -> PyJWKClient:
    # PyJWKClient caches signing keys in-process and refreshes on an unknown kid.
    return PyJWKClient(url, cache_keys=True, lifespan=300)


def verify_forge_invocation_token(
    token: str,
    *,
    app_ids: Iterable[str] | None = None,
    jwks_client: Any | None = None,
    issuer: str = FORGE_FIT_ISSUER,
) -> dict[str, Any]:
    """Verify a FIT signature, issuer, audience, and expiry; return its claims.

    ``jwks_client`` is injectable so tests can verify real signatures against a
    local key without network access.
    """
    value = str(token or "").strip()
    if not value or value.count(".") != 2:
        raise ForgeAuthError("malformed Forge invocation token")
    allowed = tuple(app_ids or configured_app_ids())
    client = jwks_client or _jwk_client()
    try:
        header = jwt.get_unverified_header(value)
        if not header.get("kid"):
            raise ForgeAuthError("Forge invocation token is missing its key id")
        signing_key = client.get_signing_key_from_jwt(value).key
        claims = jwt.decode(
            value,
            signing_key,
            algorithms=["RS256", "ES256"],
            audience=list(allowed),
            issuer=issuer,
            options={"require": ["exp", "aud", "iss"]},
        )
    except ForgeAuthError:
        raise
    except (InvalidTokenError, PyJWKClientError, ValueError) as exc:
        raise ForgeAuthError(f"invalid Forge invocation token: {exc}") from None
    return claims
