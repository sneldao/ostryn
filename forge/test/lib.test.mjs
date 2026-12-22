import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  appendAuditHistory,
  buildVerification,
  compareAudits,
  shouldAllowTransition,
} from '../src/lib.js';

const step = (op, rid, extra = {}) => ({
  step_no: 1,
  phase: 'VERIFICATION',
  operation: op,
  state: 'ABSENT',
  system_id: 'search_service',
  resource_id: rid,
  evidence_id: '',
  ...extra,
});

test('verification passes when every check has fresh compliant evidence', () => {
  const previous = {
    case_id: 'case_11',
    deletion_status: 'INCOMPLETE',
    integrity: { audit_hash: 'a'.repeat(64) },
    request: { audit_at: '2026-01-01T00:00:00Z' },
    steps: [step('VERIFY_RECORD_ABSENT', 'srch_1')],
  };
  const current = {
    case_id: 'case_11',
    deletion_status: 'COMPLETE',
    integrity: { audit_hash: 'b'.repeat(64) },
    request: { audit_at: '2026-01-02T00:00:00Z' },
    steps: [
      {
        step_no: 1,
        phase: 'VERIFICATION',
        operation: 'VERIFY_RECORD_ABSENT',
        state: 'ABSENT',
        system_id: 'search_service',
        resource_id: 'srch_1',
        evidence_id: 'evidence_09',
      },
    ],
    resources: [
      {
        resource_id: 'srch_1',
        system_id: 'search_service',
        required_treatment: 'DELETE',
        compliant_at_audit_time: true,
        evidence_id: 'evidence_09',
      },
    ],
  };
  const result = buildVerification(previous, current);
  assert.equal(result.verification_status, 'PASS');
  assert.equal(result.summary.passed, 1);
  assert.equal(result.checks[0].evidence_id, 'evidence_09');
  assert.equal(result.receipt_changed, true);
});

test('verification fails when current verdict is still INCOMPLETE', () => {
  const previous = {
    case_id: 'case_11',
    deletion_status: 'INCOMPLETE',
    integrity: { audit_hash: 'a'.repeat(64) },
    steps: [step('VERIFY_RECORD_ABSENT', 'srch_1')],
  };
  const current = {
    case_id: 'case_11',
    deletion_status: 'INCOMPLETE',
    integrity: { audit_hash: 'a'.repeat(64) },
    steps: [],
    resources: [
      {
        resource_id: 'srch_1',
        required_treatment: 'DELETE',
        compliant_at_audit_time: false,
        evidence_id: 'evidence_09',
      },
    ],
  };
  const result = buildVerification(previous, current);
  assert.equal(result.verification_status, 'FAIL');
  assert.equal(result.summary.failed, 1);
  assert.equal(result.receipt_changed, false);
});

test('not-applicable stays not-applicable and passes', () => {
  const previous = { deletion_status: 'NOT_APPLICABLE', steps: [] };
  const current = { deletion_status: 'NOT_APPLICABLE', steps: [] };
  assert.equal(buildVerification(previous, current).verification_status, 'PASS');
});

test('history appends once per receipt hash and keeps verification status', () => {
  const audit = {
    deletion_status: 'INCOMPLETE',
    integrity: { audit_hash: 'h1' },
    request: { audit_at: '2026-01-01T00:00:00Z' },
    summary: { finding_count: 4, remediation_count: 4, verification_count: 3 },
  };
  let history = appendAuditHistory([], audit, null, 't1');
  assert.equal(history.length, 1);
  history = appendAuditHistory(
    history,
    audit,
    { verification_status: 'FAIL' },
    't2',
  );
  assert.equal(history.length, 1);
  assert.equal(history[0].verification_status, 'FAIL');
});

test('compareAudits reports status change and deltas', () => {
  const prev = {
    case_id: 'c1',
    deletion_status: 'INCOMPLETE',
    integrity: { audit_hash: 'h1' },
    summary: { finding_count: 4, remediation_count: 4, verification_count: 3 },
  };
  const cur = {
    case_id: 'c1',
    deletion_status: 'COMPLETE',
    integrity: { audit_hash: 'h2' },
    summary: { finding_count: 0, remediation_count: 0, verification_count: 5 },
  };
  const result = compareAudits(prev, cur);
  assert.equal(result.status_changed, true);
  assert.equal(result.receipt_changed, true);
  assert.equal(result.finding_count_delta, -4);
  assert.equal(result.verification_count_delta, 2);
});

test('workflow gate blocks closing an unverified INCOMPLETE audit', () => {
  const decision = shouldAllowTransition({
    deletion_status: 'INCOMPLETE',
    verification: null,
  });
  assert.equal(decision.allow, false);
  assert.match(decision.message, /Re-run and verify/);
});

test('workflow gate allows closing after verification PASS', () => {
  assert.deepEqual(
    shouldAllowTransition({
      deletion_status: 'INCOMPLETE',
      verification: { verification_status: 'PASS' },
    }),
    { allow: true, reason: 'verification_passed' },
  );
});

test('workflow gate never blocks non-Ostryn issues or completed audits', () => {
  assert.equal(shouldAllowTransition(null).allow, true);
  assert.equal(shouldAllowTransition({}).allow, true);
  assert.equal(
    shouldAllowTransition({ deletion_status: 'COMPLETE' }).allow,
    true,
  );
  assert.equal(
    shouldAllowTransition({ deletion_status: 'NOT_APPLICABLE' }).allow,
    true,
  );
});

test('workflow gate blocks when verification FAILED', () => {
  const decision = shouldAllowTransition({
    deletion_status: 'INCOMPLETE',
    verification: { verification_status: 'FAIL' },
  });
  assert.equal(decision.allow, false);
});
