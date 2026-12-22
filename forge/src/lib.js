// Pure audit-comparison and verification helpers shared by the Forge resolvers
// and Node tests. Kept free of Forge imports so behavior can be tested offline.

export const OP_TO_TREATMENT = {
  VERIFY_RECORD_ABSENT: 'DELETE',
  VERIFY_RECORD_PRESENT: 'RETAIN',
  VERIFY_RECORD_REDACTED: 'REDACT',
  VERIFY_RECORD_ANONYMIZED: 'ANONYMIZE',
  VERIFY_DATA_FLOW_DISABLED: 'DISABLE',
  VERIFY_RESTORE_BLOCKED: 'BLOCK',
};

export function comparisonSummary(audit) {
  const summary = audit?.summary || {};
  return {
    status: audit?.deletion_status || null,
    audit_hash: audit?.integrity?.audit_hash || null,
    stored_at: audit?.stored_at || null,
    findings: Number(summary.finding_count || 0),
    remediations: Number(summary.remediation_count || 0),
    verifications: Number(summary.verification_count || 0),
  };
}

export function compareAudits(previousAudit, currentAudit) {
  if (!previousAudit?.case_id || previousAudit.case_id !== currentAudit.case_id) {
    return null;
  }
  const previous = comparisonSummary(previousAudit);
  const current = comparisonSummary(currentAudit);
  return {
    previous_status: previous.status,
    current_status: current.status,
    status_changed: previous.status !== current.status,
    previous_audit_hash: previous.audit_hash,
    current_audit_hash: current.audit_hash,
    receipt_changed: previous.audit_hash !== current.audit_hash,
    previous_stored_at: previous.stored_at,
    finding_count_delta: current.findings - previous.findings,
    remediation_count_delta: current.remediations - previous.remediations,
    verification_count_delta: current.verifications - previous.verifications,
  };
}

// Mirrors code/verification.py: a pass requires fresh evidence to show the
// required treatment for every prior verification step and a COMPLETE verdict.
export function buildVerification(previousAudit, currentAudit, generatedAt = null) {
  const prevSteps = (previousAudit?.steps || []).filter(
    (step) => step?.phase === 'VERIFICATION',
  );
  const currentResources = new Map(
    (currentAudit?.resources || []).map((item) => [item.resource_id, item]),
  );
  const currentSteps = new Map(
    (currentAudit?.steps || []).map((step) => [
      `${step.operation}|${step.resource_id}`,
      step,
    ]),
  );
  const checks = prevSteps.map((step) => {
    const resource = currentResources.get(step.resource_id);
    const currentStep = currentSteps.get(`${step.operation}|${step.resource_id}`);
    const expectedTreatment = OP_TO_TREATMENT[step.operation];
    const passed = Boolean(
      resource &&
        resource.compliant_at_audit_time === true &&
        resource.required_treatment === expectedTreatment &&
        resource.evidence_id,
    );
    return {
      step_no: step.step_no,
      operation: step.operation,
      state: step.state,
      system_id: step.system_id,
      resource_id: step.resource_id,
      passed,
      observed_state: currentStep
        ? currentStep.state
        : resource
          ? 'UNVERIFIED'
          : 'ABSENT_FROM_EVIDENCE',
      current_compliant: resource ? resource.compliant_at_audit_time : null,
      evidence_id: resource?.evidence_id || '',
    };
  });
  const previousStatus = previousAudit?.deletion_status || null;
  const currentStatus = currentAudit?.deletion_status || null;
  const overall =
    previousStatus === 'NOT_APPLICABLE'
      ? currentStatus === 'NOT_APPLICABLE' && checks.length === 0
      : currentStatus === 'COMPLETE' &&
        checks.length > 0 &&
        checks.every((check) => check.passed);
  const failed = checks.filter((check) => !check.passed);
  return {
    verification_status: overall ? 'PASS' : 'FAIL',
    generated_at: generatedAt || new Date().toISOString(),
    compared_to: {
      audit_hash: previousAudit?.integrity?.audit_hash || null,
      deletion_status: previousStatus,
      audit_at: previousAudit?.request?.audit_at || null,
    },
    current: {
      audit_hash: currentAudit?.integrity?.audit_hash || null,
      deletion_status: currentStatus,
      audit_at: currentAudit?.request?.audit_at || null,
    },
    receipt_changed:
      (previousAudit?.integrity?.audit_hash || null) !==
      (currentAudit?.integrity?.audit_hash || null),
    summary: {
      total: checks.length,
      passed: checks.length - failed.length,
      failed: failed.length,
    },
    checks,
  };
}

export function appendAuditHistory(
  previousHistory,
  audit,
  verification = null,
  storedAt = null,
) {
  const list = Array.isArray(previousHistory) ? previousHistory.slice(-19) : [];
  const summary = audit?.summary || {};
  const entry = {
    stored_at: storedAt || new Date().toISOString(),
    audit_at: audit?.request?.audit_at || null,
    deletion_status: audit?.deletion_status || null,
    audit_hash: audit?.integrity?.audit_hash || null,
    finding_count: Number(summary.finding_count || 0),
    remediation_count: Number(summary.remediation_count || 0),
    verification_count: Number(summary.verification_count || 0),
    verification_status: verification?.verification_status || null,
  };
  const index = list.findIndex((item) => item.audit_hash === entry.audit_hash);
  if (index >= 0) {
    list[index] = {
      ...list[index],
      ...entry,
      verification_status:
        entry.verification_status || list[index].verification_status || null,
    };
  } else {
    list.push(entry);
  }
  return list.slice(-20);
}

// Workflow close-gate decision. Returns allow=true for non-Ostryn issues (no
// stored audit), completed/not-applicable audits, and INCOMPLETE audits whose
// fresh re-audit verification passed. Everything else stays blocked.
export function shouldAllowTransition(storedAudit) {
  if (!storedAudit || !storedAudit.deletion_status) {
    return { allow: true, reason: 'not_an_ostryn_issue' };
  }
  if (storedAudit.deletion_status !== 'INCOMPLETE') {
    return { allow: true, reason: 'no_open_remediation' };
  }
  if (storedAudit.verification?.verification_status === 'PASS') {
    return { allow: true, reason: 'verification_passed' };
  }
  return {
    allow: false,
    reason: 'verification_incomplete',
    message:
      'Ostryn verification has not passed for this deletion request. Run "Re-run and verify" in the Ostryn panel and wait for PASS before closing.',
  };
}
