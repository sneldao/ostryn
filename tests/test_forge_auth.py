from __future__ import annotations

import os
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from service.forge_auth import (
    ForgeAuthError,
    verify_forge_invocation_token,
)
from service.main import require_remote_auth

APP_ID = "ari:cloud:ecosystem::app/382b4bcf-f2cf-4b5b-ac59-3e127033086a"
ISSUER = "forge/invocation-token"


def _keypair():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


class _FakeJWKS:
    def __init__(self, public_key) -> None:
        self.public_key = public_key
        self.calls = 0

    def get_signing_key_from_jwt(self, token):
        self.calls += 1
        return SimpleNamespace(key=self.public_key)


def _token(private_key, **overrides):
    now = int(time.time())
    claims = {
        "iss": ISSUER,
        "aud": APP_ID,
        "iat": now,
        "exp": now + 60,
        "app": {"id": APP_ID},
    }
    claims.update(overrides)
    return jwt.encode(
        claims, private_key, algorithm="RS256", headers={"kid": "test-kid"}
    )


class ForgeInvocationTokenTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.private_key, cls.public_key = _keypair()

    def test_valid_token_is_verified_and_returns_claims(self) -> None:
        client = _FakeJWKS(self.public_key)
        claims = verify_forge_invocation_token(
            _token(self.private_key),
            app_ids=[APP_ID],
            jwks_client=client,
        )
        self.assertEqual(claims["aud"], APP_ID)
        self.assertEqual(claims["iss"], ISSUER)
        self.assertEqual(claims["app"]["id"], APP_ID)
        self.assertEqual(client.calls, 1)

    def test_wrong_audience_is_rejected(self) -> None:
        with self.assertRaises(ForgeAuthError):
            verify_forge_invocation_token(
                _token(self.private_key, aud="ari:cloud:ecosystem::app/another"),
                app_ids=[APP_ID],
                jwks_client=_FakeJWKS(self.public_key),
            )

    def test_wrong_issuer_is_rejected(self) -> None:
        with self.assertRaises(ForgeAuthError):
            verify_forge_invocation_token(
                _token(self.private_key, iss="someone-else"),
                app_ids=[APP_ID],
                jwks_client=_FakeJWKS(self.public_key),
            )

    def test_expired_token_is_rejected(self) -> None:
        with self.assertRaises(ForgeAuthError):
            verify_forge_invocation_token(
                _token(self.private_key, exp=int(time.time()) - 10),
                app_ids=[APP_ID],
                jwks_client=_FakeJWKS(self.public_key),
            )

    def test_wrong_signing_key_is_rejected(self) -> None:
        _, other_public = _keypair()
        with self.assertRaises(ForgeAuthError):
            verify_forge_invocation_token(
                _token(self.private_key),
                app_ids=[APP_ID],
                jwks_client=_FakeJWKS(other_public),
            )

    def test_malformed_token_is_rejected(self) -> None:
        with self.assertRaises(ForgeAuthError):
            verify_forge_invocation_token("not-a-jwt", app_ids=[APP_ID])


class ForgeRemoteAuthDependencyTest(unittest.TestCase):
    def test_fit_required_rejects_missing_token(self) -> None:
        with patch.dict(os.environ, {"OSTRYN_REQUIRE_FIT": "true"}, clear=True):
            with self.assertRaises(HTTPException) as ctx:
                require_remote_auth(None)
        self.assertEqual(ctx.exception.status_code, 401)

    def test_fit_required_rejects_static_token_header(self) -> None:
        env = {
            "OSTRYN_REQUIRE_FIT": "true",
            "OSTRYN_CODEGEIST_TOKEN": "legacy-token",
        }
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaises(HTTPException) as ctx:
                require_remote_auth(None, "legacy-token")
        self.assertEqual(ctx.exception.status_code, 401)

    def test_fit_required_accepts_verified_bearer(self) -> None:
        with patch.dict(os.environ, {"OSTRYN_REQUIRE_FIT": "true"}, clear=True):
            with patch("service.main.verify_forge_invocation_token") as verify:
                verify.return_value = {"aud": APP_ID}
                require_remote_auth("Bearer a.b.c")
                verify.assert_called_once_with("a.b.c")

    def test_fit_required_rejects_invalid_bearer(self) -> None:
        with patch.dict(os.environ, {"OSTRYN_REQUIRE_FIT": "true"}, clear=True):
            with patch(
                "service.main.verify_forge_invocation_token",
                side_effect=ForgeAuthError("bad signature"),
            ):
                with self.assertRaises(HTTPException) as ctx:
                    require_remote_auth("Bearer a.b.c")
        self.assertEqual(ctx.exception.status_code, 401)

    def test_legacy_static_token_still_works_when_fit_not_required(self) -> None:
        env = {"OSTRYN_CODEGEIST_TOKEN": "legacy-token"}
        with patch.dict(os.environ, env, clear=True):
            require_remote_auth("Bearer legacy-token")
            require_remote_auth(None, "legacy-token")


if __name__ == "__main__":
    unittest.main()
