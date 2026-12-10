import { invoke, view } from '@forge/bridge';

const issueEl = document.querySelector('[data-issue]');
const formEl = document.querySelector('[data-audit-form]');
const inputEl = document.querySelector('[data-case-input]');
const buttonEl = document.querySelector('[data-run-button]');
const pickerEl = document.querySelector('[data-case-picker]');
const statusEl = document.querySelector('[data-status]');
const resultEl = document.querySelector('[data-result]');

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
                <strong>${escapeHtml(step.operation)}</strong>
                <code>${escapeHtml(step.resource_id)}</code> in
                <code>${escapeHtml(step.system_id)}</code>
                ${step.evidence_id ? `<span class="evidence">evidence: ${escapeHtml(step.evidence_id)}</span>` : ''}
              </span>
            </li>`,
        )
        .join('');
      return `<section class="phase"><h3>${phase}</h3><ol>${rows}</ol></section>`;
    })
    .join('');
}

function renderEvidence(evidence) {
  if (!evidence?.length) {
    return '';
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
      ${scope.limitation ? `<p class="scope-note">${escapeHtml(scope.limitation)}</p>` : ''}
    </section>`;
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

function renderRemediationControls(audit) {
  if (audit.deletion_status !== 'INCOMPLETE') {
    return '';
  }
  const existingItems = audit.remediation_plan?.items || [];
  const existing = existingItems.length
    ? `<p class="remediation-keys">Existing work: ${existingItems.map((item) => `<code>${escapeHtml(item.key)}</code>`).join(' ')}</p>`
    : '';
  return `
    <section class="remediation-action">
      <button type="button" data-remediate-button>Create remediation work</button>
      <span>Use the ordered remediation steps without giving Ostryn production-delete authority.</span>
      ${existing}
    </section>`;
}

function renderResult(audit) {
  const summary = audit.summary || {};
  const writeback = audit.writeback || {};
  const writebackText = writeback.commented
    ? `Audit receipt written to ${escapeHtml(writeback.issue_key)}.`
    : writeback.error
      ? 'Audit completed, but Jira comment writeback failed.'
      : 'No Jira comment was written.';
  const confluenceText = writeback.confluence_page_id
    ? `Confluence receipt page ${escapeHtml(writeback.confluence_page_id)} updated.`
    : writeback.confluence_error
      ? 'Confluence receipt writeback failed.'
      : '';
  resultEl.innerHTML = `
    <section class="verdict ${escapeHtml(audit.deletion_status)}">
      <span class="eyebrow">Deletion status</span>
      <h2>${escapeHtml(audit.deletion_status)}</h2>
      <p>${escapeHtml(summary.headline || '')}</p>
    </section>
    <section class="metrics">
      <div><strong>${summary.finding_count || 0}</strong><span>findings</span></div>
      <div><strong>${summary.remediation_count || 0}</strong><span>remediation</span></div>
      <div><strong>${summary.verification_count || 0}</strong><span>verification</span></div>
    </section>
    <p class="writeback">${writebackText}</p>
    ${confluenceText ? `<p class="writeback">${confluenceText}</p>` : ''}
    ${renderComparison(audit)}
    ${renderRemediationControls(audit)}
    ${renderIntegrity(audit)}
    ${renderEvidence(audit.evidence)}
    ${renderSteps(audit.steps)}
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
}

function renderDemoCases(cases) {
  if (!pickerEl) return;
  if (!cases?.length) {
    pickerEl.innerHTML = '<p class="muted">Curated demo cases are unavailable. Enter a case id manually.</p>';
    return;
  }
  pickerEl.innerHTML = cases
    .map(
      (item) => `
        <button type="button" class="case-card" data-select-case="${escapeHtml(item.case_id)}">
          <span class="case-title">${escapeHtml(item.title || item.key)}</span>
          <span class="case-meta"><code>${escapeHtml(item.case_id)}</code> · ${escapeHtml(item.expected_status || item.deletion_status || '')}</span>
          <span class="case-why">${escapeHtml(item.why || '')}</span>
        </button>`,
    )
    .join('');
  pickerEl.querySelectorAll('[data-select-case]').forEach((button) => {
    button.addEventListener('click', () => {
      inputEl.value = button.dataset.selectCase;
      pickerEl.querySelectorAll('.case-card').forEach((card) => card.classList.remove('selected'));
      button.classList.add('selected');
      setStatus(`Selected ${button.dataset.selectCase}. Run the audit when ready.`);
    });
  });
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

async function loadContext() {
  try {
    const context = await view.getContext();
    issueKey = context?.extension?.issue?.key || '';
    issueEl.textContent = issueKey
      ? `Issue ${issueKey}`
      : 'Issue context unavailable';
    if (issueKey) {
      try {
        const lastAudit = await invoke('getLastAudit', { issueKey });
        if (lastAudit) {
          renderResult(lastAudit);
          setStatus('Loaded the latest stored audit.', 'success');
        }
      } catch {
        setStatus('Stored audit state is unavailable.', 'error');
      }
    }
  } catch {
    issueEl.textContent = 'Issue context unavailable';
  }
}

formEl.addEventListener('submit', async (event) => {
  event.preventDefault();
  const caseId = inputEl.value.trim();
  buttonEl.disabled = true;
  resultEl.innerHTML = '';
  setStatus('Running evidence-backed audit…');
  try {
    const audit = await invoke('runAudit', { caseId, issueKey });
    renderResult(audit);
    setStatus('Audit complete.', 'success');
  } catch (error) {
    setStatus(error?.message || 'Audit failed.', 'error');
  } finally {
    buttonEl.disabled = false;
  }
});

loadContext();
loadDemoCases();
