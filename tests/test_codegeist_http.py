from __future__ import annotations

import json
import os
import unittest
from pathlib import Path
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

    def test_preflight_endpoint_reports_ready_state(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            response = TestClient(app).get("/v1/preflight")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertTrue(body["ok"])
        self.assertGreater(body["cases_loaded"], 0)
        self.assertGreater(body["demo_case_count"], 0)

    def test_workspace_verify_endpoint_compares_prior_receipt(self) -> None:
        bundle = json.loads(
            (
                Path(__file__).resolve().parents[1]
                / "fixtures"
                / "codegeist"
                / "workspace_template.json"
            ).read_text()
        )
        with patch.dict(os.environ, {}, clear=True):
            client = TestClient(app)
            audit = client.post(
                "/v1/workspace/audit",
                json={"workspace": bundle, "request_ref": "case_9001"},
            ).json()
            verified = client.post(
                "/v1/workspace/verify",
                json={
                    "workspace": bundle,
                    "request_ref": "case_9001",
                    "previous_audit": audit,
                },
            )
        self.assertEqual(verified.status_code, 200)
        body = verified.json()
        self.assertEqual(body["verification"]["verification_status"], "FAIL")
        self.assertEqual(
            body["current_audit"]["deletion_status"], audit["deletion_status"]
        )
        self.assertFalse(body["verification"]["receipt_changed"])

    def test_workspace_examples_demo_incomplete_to_complete_flip(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            client = TestClient(app)
            incomplete = client.get("/v1/workspace/examples/incomplete")
            remediated = client.get("/v1/workspace/examples/remediated")
            unknown = client.get("/v1/workspace/examples/nope")
        self.assertEqual(incomplete.status_code, 200)
        self.assertEqual(remediated.status_code, 200)
        self.assertEqual(unknown.status_code, 404)
        incomplete_body = incomplete.json()
        remediated_body = remediated.json()
        self.assertEqual(incomplete_body["request_ref"], "case_9001")
        self.assertEqual(remediated_body["request_ref"], "case_9001")
        self.assertNotEqual(incomplete_body["workspace"], remediated_body["workspace"])
        with patch.dict(os.environ, {}, clear=True):
            client = TestClient(app)
            before = client.post(
                "/v1/workspace/audit",
                json={
                    "workspace": incomplete_body["workspace"],
                    "request_ref": "case_9001",
                },
            ).json()
            verified = client.post(
                "/v1/workspace/verify",
                json={
                    "workspace": remediated_body["workspace"],
                    "request_ref": "case_9001",
                    "previous_audit": before,
                },
            ).json()
        self.assertEqual(before["deletion_status"], "INCOMPLETE")
        after = verified["current_audit"]
        verification = verified["verification"]
        self.assertEqual(after["deletion_status"], "COMPLETE")
        self.assertEqual(verification["verification_status"], "PASS")
        self.assertEqual(verification["summary"]["failed"], 0)
        self.assertGreater(verification["summary"]["total"], 0)
        self.assertTrue(verification["receipt_changed"])
        for check in verification["checks"]:
            self.assertTrue(check["passed"], check)
            self.assertTrue(check["evidence_id"])
        self.assertTrue(
            all(item["sha256"] for item in after["evidence"]),
            after["evidence"],
        )
        self.assertIn(
            "evidence/search_probe.txt",
            [item["file_path"] for item in after["evidence"]],
        )

    def test_workspace_audit_does_not_cache_bundle_bytes(self) -> None:
        bundle = json.loads(
            (
                Path(__file__).resolve().parents[1]
                / "fixtures"
                / "codegeist"
                / "workspace_template.json"
            ).read_text()
        )
        with patch.dict(os.environ, {}, clear=True):
            client = TestClient(app)
            first = client.post(
                "/v1/workspace/audit",
                json={"workspace": bundle, "request_ref": "case_9001"},
            ).json()
            second = client.post(
                "/v1/workspace/audit",
                json={"workspace": bundle, "request_ref": "case_9002"},
            ).json()
        self.assertEqual(first["deletion_status"], "INCOMPLETE")
        self.assertEqual(second["deletion_status"], "COMPLETE")
        self.assertEqual(
            first["integrity"]["workspace_bundle_hash"],
            second["integrity"]["workspace_bundle_hash"],
        )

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
