from __future__ import annotations

import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "code"))

from connectors.base import ConnectorConfigError, ConnectorError  # noqa: E402
from connectors.http_json import HTTPJSONConnector  # noqa: E402
from connectors.s3_bundle import S3BundleConnector, sign_request  # noqa: E402
from connectors.sql_tenant import (  # noqa: E402
    POSTGRES_DDL,
    PostgresTenantConnector,
    SQLiteTenantConnector,
)
from sandbox import VERIFY_AT, audit_ref, demo, init_tenant, remediate_ref  # noqa: E402
from verification import build_verification, verify_with_connector  # noqa: E402
from workspace import build_workspace_service  # noqa: E402


class SQLiteTenantConnectorTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "tenant.sqlite"
        init_tenant(self.db)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_missing_database_gives_actionable_error(self) -> None:
        connector = SQLiteTenantConnector(Path(self.tmp.name) / "missing.sqlite")
        with self.assertRaises(ConnectorConfigError) as ctx:
            connector.validate_config()
        self.assertIn("sandbox.py init", str(ctx.exception))

    def test_collects_live_evidence_with_arbitrary_resource_ids(self) -> None:
        connector = SQLiteTenantConnector(self.db)
        collection = connector.collect("case_9101")
        service = build_workspace_service(collection.to_bundle())
        audit = service.audit_case("case_9101")
        self.assertEqual(audit["deletion_status"], "INCOMPLETE")
        self.assertEqual(audit["subject"]["stable_reference"], "user_9101")
        resources = {r["resource_id"]: r for r in audit["resources"]}
        # opaque ids, not the packaged account_N/search_N fixture convention
        self.assertIn("srch_77de", resources)
        self.assertIn("prof_a91c", resources)
        self.assertTrue(
            all(not r.startswith(("account_", "search_")) for r in resources)
        )
        # historical request email resolved to the current identity
        self.assertTrue(audit["subject"]["identity_resolved"])

    def test_decoy_subject_is_not_linked(self) -> None:
        connector = SQLiteTenantConnector(self.db)
        audit = audit_ref(self.db, "case_9101")
        rids = {r["resource_id"] for r in audit["resources"]}
        self.assertNotIn("prof_e99f", rids)
        self.assertNotIn("srch_f11a", rids)
        self.assertEqual(
            connector.collect("case_9199").metadata["user_id"], "user_9199"
        )

    def test_controls_are_complete_and_not_applicable(self) -> None:
        self.assertEqual(audit_ref(self.db, "case_9102")["deletion_status"], "COMPLETE")
        self.assertEqual(
            audit_ref(self.db, "case_9103")["deletion_status"], "NOT_APPLICABLE"
        )
        self.assertEqual(
            audit_ref(self.db, "case_9199")["deletion_status"], "INCOMPLETE"
        )

    def test_remediation_requires_explicit_confirmation(self) -> None:
        connector = SQLiteTenantConnector(self.db, allow_mutations=True)
        step = {"operation": "DISABLE_DATA_FLOW", "resource_id": "flow_8f2a"}
        with self.assertRaises(ConnectorError) as ctx:
            connector.apply_remediation("case_9101", step, confirm=False)
        self.assertIn("confirmation", str(ctx.exception))

    def test_read_only_connector_refuses_mutation(self) -> None:
        connector = SQLiteTenantConnector(self.db, allow_mutations=False)
        step = {"operation": "DISABLE_DATA_FLOW", "resource_id": "flow_8f2a"}
        with self.assertRaises(ConnectorError) as ctx:
            connector.apply_remediation("case_9101", step, confirm=True)
        self.assertIn("read-only", str(ctx.exception))

    def test_closed_loop_flips_to_complete_with_passing_verification(self) -> None:
        before = audit_ref(self.db, "case_9101")
        self.assertEqual(before["deletion_status"], "INCOMPLETE")
        remediated = remediate_ref(self.db, "case_9101", confirm=True, as_of=VERIFY_AT)
        self.assertEqual(
            remediated["applied_count"], before["summary"]["remediation_count"]
        )
        connector = SQLiteTenantConnector(self.db)
        current, verification = verify_with_connector(
            connector, "case_9101", before, as_of=VERIFY_AT, generated_at=VERIFY_AT
        )
        self.assertEqual(current["deletion_status"], "COMPLETE")
        self.assertEqual(verification["verification_status"], "PASS")
        self.assertEqual(verification["summary"]["failed"], 0)
        self.assertGreater(verification["summary"]["total"], 0)
        self.assertTrue(verification["receipt_changed"])
        self.assertNotEqual(
            before["integrity"]["audit_hash"], current["integrity"]["audit_hash"]
        )
        # fresh evidence citations on every verification check
        for check in verification["checks"]:
            self.assertTrue(check["passed"], check)
            self.assertTrue(check["evidence_id"])
        self.assertEqual(current["request"]["audit_at"], VERIFY_AT)

    def test_verification_fails_before_remediation(self) -> None:
        before = audit_ref(self.db, "case_9101")
        connector = SQLiteTenantConnector(self.db)
        current, verification = verify_with_connector(
            connector, "case_9101", before, as_of=VERIFY_AT
        )
        self.assertEqual(current["deletion_status"], "INCOMPLETE")
        self.assertEqual(verification["verification_status"], "FAIL")
        self.assertGreater(verification["summary"]["failed"], 0)
        # the cutoff advanced, so the receipt hash changed even though the
        # verdict is still INCOMPLETE; a passing verification requires COMPLETE
        self.assertTrue(verification["receipt_changed"])

    def test_demo_proof_passes(self) -> None:
        result = demo(self.db)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["before"]["status"], "INCOMPLETE")
        self.assertEqual(result["after"]["status"], "COMPLETE")
        self.assertEqual(result["verification"]["status"], "PASS")


class _EvidenceHandler(BaseHTTPRequestHandler):
    payload: bytes = b"{}"
    seen_subjects: list[str] = []

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path != "/evidence":
            self.send_response(404)
            self.end_headers()
            return
        subject = parse_qs(parsed.query).get("subject", [""])[0]
        type(self).seen_subjects.append(subject)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(self.payload)))
        self.end_headers()
        self.wfile.write(self.payload)

    def log_message(self, *args) -> None:  # silence test server
        return


class HTTPJSONConnectorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        template = REPO_ROOT / "fixtures" / "codegeist" / "workspace_template.json"
        _EvidenceHandler.payload = template.read_bytes()
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), _EvidenceHandler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def test_collects_and_audits_from_http_endpoint(self) -> None:
        connector = HTTPJSONConnector(
            f"http://127.0.0.1:{self.port}",
            allowed_hosts={"127.0.0.1"},
            allow_private=True,
        )
        collection = connector.collect("case_9001")
        service = build_workspace_service(collection.to_bundle())
        audit = service.audit_case("case_9001")
        self.assertEqual(audit["deletion_status"], "INCOMPLETE")
        self.assertIn("case_9001", _EvidenceHandler.seen_subjects)

    def test_ssrf_private_target_rejected_without_explicit_opt_in(self) -> None:
        connector = HTTPJSONConnector(f"http://127.0.0.1:{self.port}")
        with self.assertRaises(ConnectorConfigError):
            connector.validate_config()
        connector = HTTPJSONConnector(
            f"https://127.0.0.1:{self.port}", allow_private=False
        )
        with self.assertRaises(ConnectorConfigError) as ctx:
            connector.validate_config()
        self.assertIn("private", str(ctx.exception).lower())

    def test_host_allowlist_is_enforced(self) -> None:
        connector = HTTPJSONConnector(
            f"http://127.0.0.1:{self.port}",
            allowed_hosts={"evidence.example.com"},
            allow_private=True,
        )
        with self.assertRaises(ConnectorConfigError) as ctx:
            connector.validate_config()
        self.assertIn("allowlist", str(ctx.exception))


class PostgresTenantConnectorTest(unittest.TestCase):
    def test_missing_psycopg_gives_actionable_error(self) -> None:
        connector = PostgresTenantConnector("postgresql://u:p@localhost:5432/tenant")
        try:
            import psycopg  # noqa: F401

            self.skipTest("psycopg is installed; live-server validation applies")
        except ImportError:
            pass
        with self.assertRaises(ConnectorConfigError) as ctx:
            connector.validate_config()
        self.assertIn("psycopg", str(ctx.exception))

    def test_blank_dsn_rejected(self) -> None:
        connector = PostgresTenantConnector("")
        with self.assertRaises(ConnectorConfigError):
            connector.validate_config()

    def test_placeholders_and_ddl_are_postgres_dialect(self) -> None:
        connector = PostgresTenantConnector("postgresql://u:p@localhost/tenant")
        sql = connector._sql("select * from profiles where user_id=? and resource_id=?")
        self.assertEqual(
            sql, "select * from profiles where user_id=%s and resource_id=%s"
        )
        self.assertIn("BIGSERIAL PRIMARY KEY", POSTGRES_DDL)
        self.assertIn("AUTOINCREMENT", SQLiteTenantConnector.ddl)


class S3BundleConnectorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        template = REPO_ROOT / "fixtures" / "codegeist" / "workspace_template.json"
        cls.payload = template.read_bytes()
        cls.captured: dict[str, Any] = {}

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:  # noqa: N802
                cls.captured["path"] = self.path
                cls.captured["authorization"] = self.headers.get("Authorization", "")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(type(self).payload_bytes)))
                self.end_headers()
                self.wfile.write(type(self).payload_bytes)

            def log_message(self, *args) -> None:
                return

        Handler.payload_bytes = cls.payload
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def _connector(self, **overrides) -> S3BundleConnector:
        params = dict(
            bucket="tenant-evidence",
            prefix="ostryn",
            region="us-west-2",
            endpoint=f"http://127.0.0.1:{self.port}",
            access_key_id="AKIDEXAMPLE",
            secret_access_key="secret",
            allow_private=True,
        )
        params.update(overrides)
        return S3BundleConnector(**params)

    def test_sig_v4_signature_is_deterministic(self) -> None:
        headers = sign_request(
            method="GET",
            url="https://example-bucket.s3.us-west-2.amazonaws.com/workspace.json",
            access_key="AKIDEXAMPLE",
            secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            region="us-west-2",
            amz_date="20261222T120000Z",
        )
        self.assertEqual(
            headers["Authorization"],
            "AWS4-HMAC-SHA256 Credential=AKIDEXAMPLE/20261222/us-west-2/s3/aws4_request, "
            "SignedHeaders=host;x-amz-content-sha256;x-amz-date, "
            "Signature=ca518ab8123ded5a74abbde75ad85275b8fc92fe4d73bf0067bb20dcd8c03ae9",
        )

    def test_collect_signs_and_audits_from_bucket(self) -> None:
        connector = self._connector()
        collection = connector.collect("case_9001")
        self.assertEqual(collection.metadata["object_key"], "ostryn/workspace.json")
        self.assertEqual(
            self.captured["path"], "/tenant-evidence/ostryn/workspace.json"
        )
        self.assertTrue(self.captured["authorization"].startswith("AWS4-HMAC-SHA256"))
        self.assertIn("Credential=AKIDEXAMPLE/", self.captured["authorization"])
        service = build_workspace_service(collection.to_bundle())
        self.assertEqual(
            service.audit_case("case_9001")["deletion_status"], "INCOMPLETE"
        )

    def test_config_errors_are_actionable(self) -> None:
        with self.assertRaises(ConnectorConfigError):
            S3BundleConnector().validate_config()  # no bucket
        with self.assertRaises(ConnectorConfigError) as ctx:
            self._connector(region="").validate_config()
        self.assertIn("REGION", str(ctx.exception))
        with self.assertRaises(ConnectorConfigError) as ctx:
            self._connector(access_key_id="", secret_access_key="").validate_config()
        self.assertIn("credentials", str(ctx.exception))
        # plain http endpoint without the explicit loopback opt-in is refused
        with self.assertRaises(ConnectorConfigError):
            self._connector(allow_private=False).validate_config()


class VerificationUnitTest(unittest.TestCase):
    def test_failed_check_reports_missing_evidence(self) -> None:
        previous = {
            "deletion_status": "INCOMPLETE",
            "integrity": {"audit_hash": "a" * 64},
            "request": {"audit_at": "2026-01-01T00:00:00Z"},
            "steps": [
                {
                    "step_no": 3,
                    "phase": "VERIFICATION",
                    "operation": "VERIFY_RECORD_ABSENT",
                    "state": "ABSENT",
                    "system_id": "search_service",
                    "resource_id": "srch_1",
                    "evidence_id": "",
                }
            ],
        }
        current = {
            "deletion_status": "COMPLETE",
            "integrity": {"audit_hash": "b" * 64},
            "request": {"audit_at": "2026-01-02T00:00:00Z"},
            "steps": [],
            "resources": [
                {
                    "resource_id": "srch_1",
                    "system_id": "search_service",
                    "required_treatment": "DELETE",
                    "compliant_at_audit_time": True,
                    "evidence_id": "",
                }
            ],
        }
        result = build_verification(previous, current)
        self.assertEqual(result["verification_status"], "FAIL")
        self.assertFalse(result["checks"][0]["passed"])


if __name__ == "__main__":
    unittest.main()
