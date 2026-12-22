import { invoke, view } from '@forge/bridge';

const issueEl = document.querySelector('[data-issue]');
const formEl = document.querySelector('[data-audit-form]');
const inputEl = document.querySelector('[data-case-input]');
const buttonEl = document.querySelector('[data-run-button]');
const pickerEl = document.querySelector('[data-case-picker]');
const statusEl = document.querySelector('[data-status]');
const preflightEl = document.querySelector('[data-preflight]');
const resultEl = document.querySelector('[data-result]');
const workspaceSectionEl = document.querySelector('[data-workspace-section]');
const workspaceJsonEl = document.querySelector('[data-workspace-json]');
const workspaceFileEl = document.querySelector('[data-workspace-file]');
const workspaceRefEl = document.querySelector('[data-workspace-ref]');
const workspaceRunEl = document.querySelector('[data-workspace-run]');
const engineNoteEl = document.querySelector('[data-engine-note]');

const WORKSPACE_BUNDLE_LIMIT = 200 * 1024;

const PHASE_LABELS = {
  FINDING: 'What remains',
  REMEDIATION: 'What to fix',
  VERIFICATION: 'How to prove it',
};

const OP_LABELS = {
  REPORT_REMAINING_RECORD: 'A record that should have been deleted still exists',
  REPORT_EXPOSED_PII: 'Identifiers that must be redacted are still exposed',
  REPORT_ACTIVE_DATA_FLOW: 'An active data flow can copy or recreate this data',
  REPORT_RESTORE_RISK: 'A backup restore path can bring this data back',
  DISABLE_DATA_FLOW: 'Disable the data flow before deleting dependent records',
  BLOCK_RESTORE: 'Block the backup from restoring this data',
  DELETE_RECORD: 'Delete the record',
  REDACT_RECORD: 'Redact the identifying fields',
  ANONYMIZE_RECORD: 'Anonymize the record',
  VERIFY_RECORD_ABSENT: 'Confirm the record is gone',
  VERIFY_RECORD_PRESENT: 'Confirm the required retained record still exists',
  VERIFY_RECORD_REDACTED: 'Confirm identifying fields were removed',
  VERIFY_RECORD_ANONYMIZED: 'Confirm the record can no longer be linked to the user',
  VERIFY_DATA_FLOW_DISABLED: 'Confirm the data flow is disabled',
  VERIFY_RESTORE_BLOCKED: 'Confirm the backup can no longer be restored',
};

const NEXT_ACTION = {
  COMPLETE:
    'No remediation is required. Re-run verification whenever the source data changes.',
  INCOMPLETE:
    'Create remediation work, fix the owning systems, then re-run and verify the fresh evidence.',
  NOT_APPLICABLE: 'No deletion action is required for this request.',
};

let issueKey = '';

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

function setStatus(message, tone = 'info') {
  statusEl.textContent = message;
  statusEl.dataset.tone = tone;
}

function opLabel(operation) {
  return OP_LABELS[operation] || 'Policy action required';
}

function renderSteps(steps) {
  if (!steps?.length) {
    return '<p class="muted">No ordered steps are required for this outcome.</p>';
  }
  const phases = ['FINDING', 'REMEDIATION', 'VERIFICATION'];
  return phases
    .map((phase) => {
      const group = steps.filter((step) => step.phase === phase);
      if (!group.length) return '';
      const rows = group
        .map(
          (step) => `
            <li>
              <span class="step-no">${step.step_no}</span>
              <span>
                <strong>${escapeHtml(opLabel(step.operation))}</strong>
                — <code>${escapeHtml(step.resource_id)}</code> in
                <code>${escapeHtml(step.system_id)}</code>
                ${step.evidence_id ? `<span class="evidence">evidence: ${escapeHtml(step.evidence_id)}</span>` : ''}
              </span>
            </li>`,
        )
        .join('');
      return `<section class="phase"><h3>${PHASE_LABELS[phase]}</h3><ol>${rows}</ol></section>`;
    })
    .join('');
}

function renderEvidence(evidence) {
  if (!evidence?.length) {
    return '<p class="muted">No external evidence citations for this outcome.</p>';
  }
  const rows = evidence
    .map(
      (item) => `
        <li>
          <code>${escapeHtml(item.evidence_id)}</code>
          <span>${escapeHtml(item.origin || 'unknown origin')}</span>
          <small>${escapeHtml(item.captured_at || '')}${item.file_path ? ` · ${escapeHtml(item.file_path)}` : ''}</small>
          ${item.sha256 ? `<small class="hash">sha256 ${escapeHtml(item.sha256.slice(0, 20))}…</small>` : ''}
        </li>`,
    )
    .join('');
  return `<section class="evidence-list"><h3>Evidence receipts</h3><ul>${rows}</ul></section>`;
}

function renderIntegrity(audit) {
  const integrity = audit.integrity || {};
  if (!integrity.audit_hash) {
    return '';
  }
  const scope = audit.assessment_scope || {};
  const systems = (scope.checked_systems || [])
    .map((system) => `<code>${escapeHtml(system)}</code>`)
    .join(' ');
  return `
    <section class="integrity">
      <h3>Receipt integrity</h3>
      <dl>
        <div><dt>Audit fingerprint</dt><dd title="${escapeHtml(integrity.audit_hash)}">${escapeHtml(integrity.audit_hash.slice(0, 24))}…</dd></div>
        <div><dt>Cited evidence</dt><dd title="${escapeHtml(integrity.evidence_bundle_hash || '')}">${escapeHtml((integrity.evidence_bundle_hash || '').slice(0, 24))}…</dd></div>
        <div><dt>Workspace bundle</dt><dd title="${escapeHtml(scope.workspace_bundle?.workspace_bundle_hash || '')}">${escapeHtml((scope.workspace_bundle?.workspace_bundle_hash || '').slice(0, 24))}…</dd></div>
        <div><dt>Algorithm</dt><dd>${escapeHtml(integrity.algorithm || '')}</dd></div>
      </dl>
      ${systems ? `<p class="coverage"><strong>Evidence boundary:</strong> ${systems}</p>` : ''}
      ${renderCoverage(scope)}
      ${scope.limitation ? `<p class="scope-note">${escapeHtml(scope.limitation)}</p>` : ''}
    </section>`;
}

function renderCoverage(scope) {
  const cov = scope.coverage;
  if (!cov) return '';
  const checked = (cov.checked || [])
    .map((s) => `<span class="cov-checked"><strong>${escapeHtml(s)}</strong></span>`)
    .join(' ');
  const unchecked = (cov.not_checked || [])
    .map((s) => `<span class="cov-unchecked">${escapeHtml(s)}</span>`)
    .join(' ');
  return `
    <div class="coverage-matrix">
      <h4>System coverage</h4>
      <p><span class="cov-label">Checked:</span> ${checked || '<em>none</em>'}</p>
      <p><span class="cov-label">Not checked (no evidence supplied):</span> ${unchecked || '<em>none</em>'}</p>
    </div>`;
}

function signedDelta(value) {
  if (!value) return '0';
  return value > 0 ? `+${value}` : String(value);
}

function renderComparison(audit) {
  const comparison = audit.comparison;
  if (!comparison) {
    return '';
  }
  const state = comparison.status_changed
    ? `${escapeHtml(comparison.previous_status)} → ${escapeHtml(comparison.current_status)}`
    : `unchanged at ${escapeHtml(comparison.current_status)}`;
  const receipt = comparison.receipt_changed
    ? 'Receipt fingerprint changed; inspect the evidence boundary before closure.'
    : 'Receipt fingerprint unchanged; the evidence-supported outcome is stable.';
  return `
    <section class="comparison">
      <h3>Re-audit comparison</h3>
      <p><strong>${state}</strong> · ${escapeHtml(receipt)}</p>
      <dl>
        <div><dt>Findings</dt><dd>${signedDelta(comparison.finding_count_delta)}</dd></div>
        <div><dt>Remediation</dt><dd>${signedDelta(comparison.remediation_count_delta)}</dd></div>
        <div><dt>Verification</dt><dd>${signedDelta(comparison.verification_count_delta)}</dd></div>
      </dl>
    </section>`;
}

function renderVerification(audit) {
  const verification = audit.verification;
  if (!verification) {
    return '';
  }
  const checks = (verification.checks || [])
    .map(
      (check) => `
        <li class="verification-check ${check.passed ? 'pass' : 'fail'}">
          <span class="check-mark">${check.passed ? 'PASS' : 'FAIL'}</span>
          <span>
            <strong>${escapeHtml(opLabel(check.operation))}</strong>
            — <code>${escapeHtml(check.resource_id)}</code> in
            <code>${escapeHtml(check.system_id)}</code>
            ${check.evidence_id ? `<span class="evidence">fresh evidence: ${escapeHtml(check.evidence_id)}</span>` : '<span class="evidence">no fresh evidence cited</span>'}
          </span>
        </li>`,
    )
    .join('');
  const passed = verification.verification_status === 'PASS';
  return `
    <section class="verification-result ${passed ? 'pass' : 'fail'}">
      <h3>Verification: ${escapeHtml(verification.verification_status)}</h3>
      <p>${passed
        ? 'Fresh evidence supports every required final state. The closure gate is satisfied for this receipt.'
        : 'Fresh evidence does not yet support every required final state. Closure remains blocked.'}</p>
      <p class="muted">Checks passed: ${verification.summary?.passed || 0}/${verification.summary?.total || 0}${verification.receipt_changed ? ' · receipt fingerprint changed' : ' · receipt fingerprint unchanged'}</p>
      ${checks ? `<ul class="verification-checks">${checks}</ul>` : ''}
    </section>`;
}

function renderHistory(audit) {
  const history = audit.audit_history || [];
  if (!history.length) return '';
  const rows = history
    .slice()
    .reverse()
    .map(
      (entry) => `
        <li>
          <span class="history-status ${escapeHtml(entry.deletion_status || '')}">${escapeHtml(entry.deletion_status || 'UNKNOWN')}</span>
          <span>${escapeHtml(entry.stored_at || '')}</span>
          <code>${escapeHtml(String(entry.audit_hash || '').slice(0, 12))}…</code>
          ${entry.verification_status ? `<span class="history-verify ${entry.verification_status === 'PASS' ? 'pass' : 'fail'}">verification ${escapeHtml(entry.verification_status)}</span>` : ''}
        </li>`,
    )
    .join('');
  return `
    <section class="audit-history">
      <h3>Audit history</h3>
      <ol>${rows}</ol>
    </section>`;
}

function renderTechnicalDetails(audit) {
  const rawRows = (audit.steps || [])
    .map(
      (step) => `<tr><td>${step.step_no}</td><td>${escapeHtml(step.phase)}</td><td><code>${escapeHtml(step.operation)}</code></td><td><code>${escapeHtml(step.system_id)}</code></td><td><code>${escapeHtml(step.resource_id)}</code></td><td>${escapeHtml(step.state)}</td><td>${escapeHtml(step.evidence_id || '—')}</td></tr>`,
    )
    .join('');
  return `
    <details class="technical-details">
      <summary>Technical details (operation codes, hashes, evidence boundary)</summary>
      ${renderIntegrity(audit)}
      ${renderEvidence(audit.evidence)}
      <div class="raw-table-wrap">
        <table class="raw-table">
          <thead><tr><th>#</th><th>Phase</th><th>Operation</th><th>System</th><th>Resource</th><th>State</th><th>Evidence</th></tr></thead>
          <tbody>${rawRows}</tbody>
        </table>
      </div>
    </details>`;
}

function renderRemediationControls(audit) {
  if (audit.deletion_status !== 'INCOMPLETE') {
    return '';
  }
  const existingItems = audit.remediation_plan?.items || [];
  const existing = existingItems.length
    ? `<p class="remediation-keys">Existing work: ${existingItems.map((item) => `<code>${escapeHtml(item.key)}</code>`).join(' ')}</p>`
    : '';
  const workspaceAudit =
    audit.assessment_scope?.workspace_bundle?.fictional_data === false;
  const verifyButton = workspaceAudit
    ? '<p class="muted">To verify a workspace audit, update your evidence bundle and run the workspace audit again — the new receipt is compared with the stored one.</p>'
    : '<button type="button" data-verify-button>Re-run and verify</button>';
  return `
    <section class="remediation-action">
      <button type="button" data-remediate-button>Create remediation work</button>
      <span>Use the ordered remediation steps without giving Ostryn production-delete authority.</span>
      ${verifyButton}
      <span>Verification re-collects evidence, re-audits, and only passes when every check is supported by fresh evidence.</span>
      ${existing}
    </section>`;
}

function renderGraphAction() {
  return `
    <section class="graph-action">
      <button type="button" data-graph-button>Publish receipt to Teamwork Graph</button>
      <span>Publishes a minimized receipt (verdict, fingerprints, systems — no subject identifiers) as a Teamwork Graph document linked to this issue. Requires the connector to be connected by an org admin.</span>
    </section>`;
}

function renderResult(audit) {
  const summary = audit.summary || {};
  const writeback = audit.writeback || {};
  const writebackText = writeback.commented
    ? `Audit receipt written to ${escapeHtml(writeback.issue_key)}.`
    : writeback.error
      ? 'Audit completed, but the Jira comment receipt could not be written. The receipt is still stored on this issue.'
      : 'No Jira comment was written.';
  const confluenceText = writeback.confluence_page_id
    ? `Confluence receipt page ${escapeHtml(writeback.confluence_page_id)} updated.`
    : writeback.confluence_not_configured || writeback.confluence_configured === false
      ? 'Confluence receipt is not configured on this site — the full receipt is stored on this issue (comment + property).'
      : writeback.confluence_error
        ? 'Optional Confluence receipt could not be written; the full receipt is still stored on this issue.'
        : '';
  resultEl.innerHTML = `
    <section class="verdict ${escapeHtml(audit.deletion_status)}">
      <span class="eyebrow">Deletion status</span>
      <h2>${escapeHtml(audit.deletion_status)}</h2>
      <p>${escapeHtml(summary.headline || '')}</p>
      <p class="next-action"><strong>Next:</strong> ${escapeHtml(NEXT_ACTION[audit.deletion_status] || 'Review the findings below.')}</p>
    </section>
    <section class="metrics">
      <div><strong>${summary.finding_count || 0}</strong><span>findings</span></div>
      <div><strong>${summary.remediation_count || 0}</strong><span>remediation</span></div>
      <div><strong>${summary.verification_count || 0}</strong><span>verification</span></div>
    </section>
    <p class="writeback">${writebackText}</p>
    ${confluenceText ? `<p class="writeback">${escapeHtml(confluenceText)}</p>` : ''}
    ${renderVerification(audit)}
    ${renderComparison(audit)}
    ${renderRemediationControls(audit)}
    ${renderGraphAction()}
    ${renderHistory(audit)}
    ${renderSteps(audit.steps)}
    ${renderTechnicalDetails(audit)}
  `;
  const remediateButton = resultEl.querySelector('[data-remediate-button]');
  remediateButton?.addEventListener('click', async () => {
    remediateButton.disabled = true;
    setStatus('Creating remediation work…');
    try {
      const plan = await invoke('createRemediationPlan', { issueKey });
      const keys = (plan.items || []).map((item) => item.key).join(', ');
      setStatus(
        keys
          ? `Remediation work ready: ${keys}${plan.already_exists ? ' (existing)' : ''}.`
          : `No remediation work required: ${plan.reason || 'none'}.`,
        'success',
      );
      renderResult({ ...audit, remediation_plan: plan });
    } catch (error) {
      setStatus(error?.message || 'Unable to create remediation work.', 'error');
      remediateButton.disabled = false;
    }
  });
  const graphButton = resultEl.querySelector('[data-graph-button]');
  graphButton?.addEventListener('click', async () => {
    graphButton.disabled = true;
    setStatus('Publishing minimized receipt to Teamwork Graph…');
    try {
      const result = await invoke('ingestAuditReceiptToGraph', { issueKey });
      if (result?.ingested) {
        setStatus('Receipt published to Teamwork Graph.', 'success');
      } else {
        setStatus(
          result?.hint || result?.error || 'Teamwork Graph ingestion is unavailable on this site.',
          'error',
        );
        graphButton.disabled = false;
      }
    } catch (error) {
      setStatus(error?.message || 'Teamwork Graph ingestion failed.', 'error');
      graphButton.disabled = false;
    }
  });
  const verifyButton = resultEl.querySelector('[data-verify-button]');
  verifyButton?.addEventListener('click', async () => {
    verifyButton.disabled = true;
    setStatus('Re-collecting evidence and verifying…');
    try {
      const verified = await invoke('verifyRemediation', { issueKey });
      renderResult(verified);
      const status = verified.verification?.verification_status || 'UNKNOWN';
      setStatus(
        status === 'PASS'
          ? 'Verification passed on fresh evidence.'
          : 'Verification did not pass yet — remediation is still incomplete.',
        status === 'PASS' ? 'success' : 'error',
      );
    } catch (error) {
      setStatus(error?.message || 'Verification failed.', 'error');
      verifyButton.disabled = false;
    }
  });
}

function renderDemoCases(cases) {
  if (!pickerEl) return;
  if (!cases?.length) {
    pickerEl.innerHTML = '<p class="muted">Curated demo requests are unavailable. Enter a deletion-request reference manually.</p>';
    return;
  }
  pickerEl.innerHTML = cases
    .map((item) => {
      const ref = item.request_ref || item.case_id;
      return `
        <button type="button" class="case-card" data-select-case="${escapeHtml(ref)}">
          <span class="case-title">${escapeHtml(item.title || item.key)}</span>
          <span class="case-meta"><code>${escapeHtml(ref)}</code></span>
          <span class="case-why">${escapeHtml(item.why || '')}</span>
        </button>`;
    })
    .join('');
  pickerEl.querySelectorAll('[data-select-case]').forEach((button) => {
    button.addEventListener('click', () => {
      inputEl.value = button.dataset.selectCase;
      pickerEl.querySelectorAll('.case-card').forEach((card) => card.classList.remove('selected'));
      button.classList.add('selected');
      setStatus(`Selected ${button.dataset.selectCase}. Run the audit when ready.`);
    });
  });
  // Zero-config default: pre-select the hero scenario when the operator has
  // not typed/detected a reference, so one click on Run audit just works.
  if (!inputEl.value.trim()) {
    const hero =
      pickerEl.querySelector('[data-select-case="DSR-2026-0011"]') ||
      pickerEl.querySelector('.case-card');
    if (hero) {
      hero.classList.add('selected');
      inputEl.value = hero.dataset.selectCase;
    }
  }
}

async function loadDemoCases() {
  if (!pickerEl) return;
  pickerEl.innerHTML = '<p class="muted">Loading curated demo scenarios…</p>';
  try {
    const response = await invoke('getDemoCases', {});
    renderDemoCases(response?.demo_cases || []);
  } catch {
    renderDemoCases([]);
  }
}

function renderPreflight(result) {
  if (!preflightEl || !result) return;
  const checks = result.checks || [];
  const failed = checks.filter((check) => !check.ok);
  const rows = checks
    .map(
      (check) => `
        <li class="${check.ok ? 'pass' : 'fail'}">
          <span class="check-mark">${check.ok ? 'OK' : 'ATTENTION'}</span>
          <span>
            <strong>${escapeHtml(check.label)}</strong>
            ${check.detail ? `— ${escapeHtml(check.detail)}` : ''}
            ${check.action ? `<span class="evidence">${escapeHtml(check.action)}</span>` : ''}
          </span>
        </li>`,
    )
    .join('');
  preflightEl.innerHTML = `
    <summary>System check${failed.length ? ` (${failed.length} item${failed.length === 1 ? '' : 's'} need attention)` : ' (all clear)'}</summary>
    <ul class="preflight-checks">${rows}</ul>`;
  preflightEl.classList.toggle('has-failures', failed.length > 0);
}

async function runPreflight() {
  if (!preflightEl) return null;
  try {
    const result = await invoke('preflight', { issueKey });
    renderPreflight(result);
    return result;
  } catch (error) {
    renderPreflight({
      checks: [
        {
          id: 'preflight',
          ok: false,
          label: 'Panel self-check failed',
          detail: String(error?.message || error),
          action: 'Reload the issue panel; if it persists, verify the app installation and remote service.',
        },
      ],
    });
    return null;
  }
}

async function runAuditFlow(caseId) {
  buttonEl.disabled = true;
  resultEl.innerHTML = '';
  setStatus('Running evidence-backed audit… First run may take up to a minute while the evidence workspace is loaded.');
  try {
    const audit = await invoke('runAudit', { caseId, issueKey });
    renderResult(audit);
    setStatus('Audit complete.', 'success');
  } catch (error) {
    setStatus(error?.message || 'Audit failed.', 'error');
  } finally {
    buttonEl.disabled = false;
  }
}

async function loadContext() {
  try {
    const context = await view.getContext();
    issueKey = context?.extension?.issue?.key || '';
    issueEl.textContent = issueKey
      ? `Issue ${issueKey}`
      : 'Issue context unavailable';
    const preflight = await runPreflight();
    if (preflight && !preflight.ok && !preflight.has_stored_audit) {
      const firstFailure = (preflight.checks || []).find((check) => !check.ok);
      if (firstFailure?.action) {
        setStatus(`${firstFailure.label}: ${firstFailure.action}`, 'error');
      }
    }
    if (issueKey) {
      let lastAudit = null;
      try {
        lastAudit = await invoke('getLastAudit', { issueKey });
      } catch {
        setStatus('Stored audit state is unavailable. You can still run a fresh audit.', 'error');
      }
      if (lastAudit) {
        renderResult(lastAudit);
        setStatus('Loaded the latest stored audit.', 'success');
        return;
      }
      // Zero-config intake: no stored audit yet, but the issue text carries a
      // deletion-request reference — run the audit automatically on open.
      try {
        const detected = await invoke('detectRequestRef', { issueKey });
        const ref = detected?.requestRef || '';
        if (ref) {
          inputEl.value = ref;
          setStatus(`Detected ${ref} on this issue — running the audit.`, 'success');
          await runAuditFlow(ref);
        }
      } catch {
        // Detection is best-effort; the picker/manual path remains available.
      }
    }
  } catch {
    issueEl.textContent = 'Issue context unavailable';
    setStatus('Issue context unavailable. Use the manual reference field below.', 'error');
  }
}

formEl.addEventListener('submit', async (event) => {
  event.preventDefault();
  await runAuditFlow(inputEl.value.trim());
});

loadContext();
loadDemoCases();

// --- bring-your-own workspace ------------------------------------------------

const workspaceExampleEls = document.querySelectorAll('[data-workspace-example]');
for (const exampleButton of workspaceExampleEls) {
  exampleButton.addEventListener('click', async () => {
    const kind = exampleButton.dataset.workspaceExample;
    exampleButton.disabled = true;
    setStatus(`Loading the ${kind} example workspace…`);
    try {
      const example = await invoke('getWorkspaceExample', { kind });
      workspaceJsonEl.value = JSON.stringify(example.workspace, null, 2);
      workspaceRefEl.value = example.request_ref || 'case_9001';
      setStatus(
        `Loaded the ${kind} example (${example.request_ref}). ${kind === 'incomplete' ? 'Run the audit to get the INCOMPLETE baseline, then load the remediated example.' : 'Run the audit to compare the fresh receipt and verification with the stored one.'}`,
        'success',
      );
    } catch (error) {
      setStatus(error?.message || `Unable to load the ${kind} example.`, 'error');
    } finally {
      exampleButton.disabled = false;
    }
  });
}

if (workspaceFileEl) {
  workspaceFileEl.addEventListener('change', async () => {
    const file = workspaceFileEl.files?.[0];
    if (!file) return;
    if (file.size > WORKSPACE_BUNDLE_LIMIT) {
      setStatus(`Workspace file exceeds the ${Math.round(WORKSPACE_BUNDLE_LIMIT / 1024)} KB limit.`, 'error');
      return;
    }
    workspaceJsonEl.value = await file.text();
    setStatus(`Loaded ${file.name} into the workspace editor.`);
  });
}

async function runWorkspaceAudit() {
  const raw = workspaceJsonEl.value.trim();
  const requestRef = workspaceRefEl.value.trim();
  if (!raw) {
    setStatus('Paste or upload a workspace bundle (JSON) first.', 'error');
    return;
  }
  if (new Blob([raw]).size > WORKSPACE_BUNDLE_LIMIT) {
    setStatus(`Workspace bundle exceeds the ${Math.round(WORKSPACE_BUNDLE_LIMIT / 1024)} KB limit. Trim evidence files and retry.`, 'error');
    return;
  }
  let workspace;
  try {
    workspace = JSON.parse(raw);
  } catch (error) {
    setStatus(`Workspace bundle is not valid JSON: ${error.message}`, 'error');
    return;
  }
  if (!requestRef) {
    setStatus('Enter the request reference to audit (from your bundle).', 'error');
    return;
  }
  buttonEl.disabled = true;
  workspaceRunEl.disabled = true;
  resultEl.innerHTML = '';
  setStatus('Running audit on your workspace… First run may take up to a minute.');
  try {
    const audit = await invoke('runWorkspaceAudit', { workspace, requestRef, issueKey });
    renderResult(audit);
    setStatus(
      audit.verification
        ? `Workspace audit complete — verification ${audit.verification.verification_status}.`
        : 'Workspace audit complete.',
      audit.verification?.verification_status === 'FAIL' ? 'error' : 'success',
    );
  } catch (error) {
    setStatus(error?.message || 'Workspace audit failed.', 'error');
  } finally {
    buttonEl.disabled = false;
    workspaceRunEl.disabled = false;
  }
}

if (workspaceRunEl) {
  workspaceRunEl.addEventListener('click', runWorkspaceAudit);
}

if (engineNoteEl) {
  engineNoteEl.textContent =
    ' Verdicts are computed by a deterministic engine and reproducible from the cited evidence.';
}
