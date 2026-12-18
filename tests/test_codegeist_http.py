from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient

from service.main import app, require_remote_auth


class RemoteAuthTest(unittest.TestCase):
    def test_auth_is_open_only_when_token_is_not_configured(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            require_remote_auth(None)

    def test_strict_auth_rejects_missing_server_token_configuration(self) -> None:
        with patch.dict(os.environ, {"OSTRYN_REQUIRE_AUTH": "true"}, clear=True):
            with self.assertRaises(HTTPException) as missing_config:
                require_remote_auth(None)
            self.assertEqual(missing_config.exception.status_code, 503)

    def test_configured_token_rejects_missing_and_wrong_bearer(self) -> None:
        with patch.dict(os.environ, {"OSTRYN_CODEGEIST_TOKEN": "test-token"}):
            with self.assertRaises(HTTPException) as missing:
                require_remote_auth(None)
            self.assertEqual(missing.exception.status_code, 401)
            with self.assertRaises(HTTPException) as wrong:
                require_remote_auth("Bearer wrong")
            self.assertEqual(wrong.exception.status_code, 401)

    def test_configured_token_accepts_matching_bearer(self) -> None:
        with patch.dict(os.environ, {"OSTRYN_CODEGEIST_TOKEN": "test-token"}):
            require_remote_auth("Bearer test-token")

    def test_configured_token_accepts_forge_remote_header(self) -> None:
        with patch.dict(os.environ, {"OSTRYN_CODEGEIST_TOKEN": "test-token"}):
            require_remote_auth(None, "test-token")


class HttpContractTest(unittest.TestCase):
    def test_health_includes_contract_auth_and_request_id(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertIn("x-request-id", response.headers)
        body = response.json()
        self.assertEqual(body["contract_version"], "2026-12-09.audit-receipt.v1")
        self.assertFalse(body["auth_configured"])
        self.assertFalse(body["strict_auth_required"])

    def test_demo_cases_endpoint_returns_curated_controls(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).get("/v1/demo-cases")
        self.assertEqual(response.status_code, 200)
        cases = response.json()["demo_cases"]
        self.assertEqual(cases[0]["case_id"], "case_11")
        self.assertEqual(cases[0]["request_ref"], "DSR-2026-0011")
        self.assertNotIn("expected_status", cases[0])
        self.assertEqual(cases[0]["deletion_status"], "INCOMPLETE")
        self.assertTrue(response.json()["fictional_data"])

    def test_audit_endpoint_accepts_request_ref(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = TestClient(app)
            response = client.post("/v1/audits", json={"request_ref": "DSR-2026-0011"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["deletion_status"], "INCOMPLETE")
        with patch.dict(os.environ, {}, clear=True):
            client = TestClient(app)
            missing = client.post("/v1/audits", json={"request_ref": "DSR-9999-9999"})
        self.assertEqual(missing.status_code, 404)

    def test_evidence_boundary_endpoint_exposes_workspace_fingerprint(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).get("/v1/evidence-boundary")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["contract_version"], "2026-12-09.audit-receipt.v1")
        boundary = body["evidence_boundary"]
        self.assertEqual(len(boundary["workspace_bundle_hash"]), 64)
        self.assertTrue(boundary["fictional_data"])
        self.assertIn("evidence_origins", boundary)


if __name__ == "__main__":
    unittest.main()
