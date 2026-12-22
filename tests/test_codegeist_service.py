from __future__ import annotations

import csv
import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "code"))

from codegeist_audit import AuditService, CaseNotFoundError  # noqa: E402


class AuditServiceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.service = AuditService()

    def test_hero_case_matches_public_sample_steps(self) -> None:
        result = self.service.audit_case("case_11")
        with (REPO_ROOT / "dataset" / "sample_output.csv").open(newline="") as f:
            expected = next(
                json.loads(r["steps_json"])
                for r in csv.DictReader(f)
                if r["case_id"] == "case_11"
            )
        self.assertEqual(result["deletion_status"], "INCOMPLETE")
        self.assertEqual(result["steps"], expected)
        self.assertEqual(
            result["summary"]["finding_systems"],
            [
                "analytics_platform",
                "integration_service",
                "search_service",
                "support_platform",
            ],
        )
        self.assertEqual(result["summary"]["finding_count"], 4)
        self.assertEqual(result["summary"]["evidence_ids"], ["evidence_03"])
        self.assertEqual(result["evidence"][0]["origin"], "customer_account_service")
        self.assertEqual(len(result["evidence"][0]["sha256"]), 64)
        self.assertGreater(result["evidence"][0]["bytes"], 0)

    def test_complete_control_case(self) -> None:
        result = self.service.audit_case("case_01")
        self.assertEqual(result["deletion_status"], "COMPLETE")
        self.assertEqual(result["summary"]["finding_count"], 0)
        self.assertEqual(result["summary"]["verification_count"], 1)

    def test_not_applicable_control_case(self) -> None:
        result = self.service.audit_case("case_533")
        self.assertEqual(result["deletion_status"], "NOT_APPLICABLE")
        self.assertEqual(result["steps"], [])

    def test_response_minimizes_subject_identifiers(self) -> None:
        result = self.service.audit_case("case_11")
        payload = json.dumps(result)
        self.assertNotIn("request_text", payload)
        self.assertNotIn("novak.tomasz", payload)
        self.assertNotIn("@icloud", payload)
        self.assertNotIn("@yahoo", payload)

    def test_integrity_receipt_is_deterministic(self) -> None:
        first = self.service.audit_case("case_11")
        second = self.service.audit_case("case_11")
        self.assertEqual(
            first["integrity"]["audit_hash"], second["integrity"]["audit_hash"]
        )
        self.assertEqual(len(first["integrity"]["audit_hash"]), 64)
        self.assertEqual(len(first["integrity"]["request_hash"]), 64)
        self.assertEqual(len(first["integrity"]["evidence_bundle_hash"]), 64)
        self.assertEqual(
            first["integrity"]["algorithm"],
            "sha256-canonical-json-v1",
        )

    def test_evidence_does_not_postdate_audit_cutoff(self) -> None:
        for item in self.service.demo_cases():
            result = self.service.audit_case(item["case_id"])
            for evidence in result["evidence"]:
                self.assertLessEqual(
                    evidence["captured_at"],
                    result["request"]["audit_at"],
                    item["case_id"],
                )
            self.assertTrue(result["assessment_scope"]["evidence_cutoff_enforced"])

    def test_curated_demo_cases_match_expected_statuses(self) -> None:
        cases = self.service.demo_cases()
        self.assertEqual(
            {item["key"]: item["case_id"] for item in cases},
            {
                "hero_incomplete": "case_11",
                "restore_risk": "case_14",
                "complete_control": "case_01",
                "not_applicable_control": "case_533",
            },
        )
        # Expected verdicts live in the gitignored expectations file and must
        # never be exposed through the demo API. The clean product repository
        # ships without that regression-only file, so skip there.
        expectations_path = (
            REPO_ROOT / "fixtures" / "codegeist" / "expected_statuses.json"
        )
        if not expectations_path.exists():
            self.skipTest("regression-only expectations file not present")
        expected = json.loads(expectations_path.read_text())["demo_cases"]
        for item in cases:
            self.assertNotIn("expected_status", item)
            self.assertEqual(item["deletion_status"], expected[item["key"]])

    def test_request_refs_and_emails_resolve_to_demo_cases(self) -> None:
        self.assertEqual(self.service.resolve_request("DSR-2026-0011"), "case_11")
        self.assertEqual(self.service.resolve_request("dsr-2026-0014"), "case_14")
        self.assertEqual(
            self.service.resolve_request("novak.tomasz@icloud.com"), "case_11"
        )
        self.assertEqual(self.service.resolve_request("case_01"), "case_01")
        with self.assertRaises(CaseNotFoundError):
            self.service.resolve_request("DSR-9999-9999")
        hero = self.service.audit_case("DSR-2026-0011")
        self.assertEqual(hero["deletion_status"], "INCOMPLETE")
        self.assertEqual(hero["case_id"], "case_11")

    def test_demo_cases_expose_request_refs(self) -> None:
        cases = {item["key"]: item for item in self.service.demo_cases()}
        self.assertEqual(cases["hero_incomplete"]["request_ref"], "DSR-2026-0011")
        self.assertEqual(
            cases["hero_incomplete"]["requester_email"], "novak.tomasz@icloud.com"
        )

    def test_workspace_evidence_boundary_is_fingerprinted(self) -> None:
        boundary = self.service.evidence_boundary
        self.assertEqual(len(boundary["workspace_bundle_hash"]), 64)
        self.assertGreaterEqual(boundary["input_file_count"], 100)
        self.assertEqual(boundary["evidence_item_count"], 94)
        self.assertTrue(boundary["fictional_data"])
        result = self.service.audit_case("case_11")
        workspace = result["assessment_scope"]["workspace_bundle"]
        self.assertEqual(
            workspace["workspace_bundle_hash"],
            boundary["workspace_bundle_hash"],
        )
        self.assertEqual(workspace["fictional_data"], True)

    def test_unknown_case_raises(self) -> None:
        with self.assertRaises(CaseNotFoundError):
            self.service.audit_case("case_missing")


if __name__ == "__main__":
    unittest.main()
