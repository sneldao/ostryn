import { invoke, view } from '@forge/bridge';

const projectEl = document.querySelector('[data-project]');
const formEl = document.querySelector('[data-queue-form]');
const targetEl = document.querySelector('[data-queue-target]');
const runEl = document.querySelector('[data-queue-run]');
const statusEl = document.querySelector('[data-queue-status]');
const resultEl = document.querySelector('[data-queue-result]');
const queueListEl = document.querySelector('[data-queue-list]');
const queueLoadingEl = document.querySelector('[data-queue-loading]');

const ISSUE_KEY_RE = /^[A-Z][A-Z0-9_]{1,19}-[1-9][0-9]*$/;

let projectKey = '';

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

function renderQueue(response) {
  if (!queueListEl) return;
  const items = response?.items || [];
  if (queueLoadingEl) queueLoadingEl.hidden = true;
  if (!items.length) {
    queueListEl.innerHTML =
      '<div class="queue-empty">No remediation work yet. Run an incomplete audit and choose <strong>Create remediation work</strong> in the issue panel.</div>';
    return;
  }
  const rows = items
    .map(
      (item) => `
        <tr>
          <td><a href="${escapeHtml(item.url || '#')}" target="_blank" rel="noreferrer">${escapeHtml(item.key)}</a></td>
          <td>${escapeHtml(item.summary)}</td>
          <td>${escapeHtml(item.status)}</td>
          <td>${escapeHtml(item.assignee)}</td>
          <td>${item.parent ? `<a href="${escapeHtml((item.url || '').replace(/\/browse\/.*$/, ''))}/browse/${escapeHtml(item.parent)}" target="_blank" rel="noreferrer">${escapeHtml(item.parent)}</a>` : '—'}</td>
        </tr>`,
    )
    .join('');
  queueListEl.innerHTML = `
    <table class="queue-table">
      <thead><tr><th>Issue</th><th>Summary</th><th>Status</th><th>Assignee</th><th>Parent request</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
}

function renderAudit(audit) {
  const summary = audit.summary || {};
  const next = {
    COMPLETE: 'No remediation required.',
    INCOMPLETE: 'Open the issue panel to create remediation work and re-run verification.',
    NOT_APPLICABLE: 'No deletion action required.',
  }[audit.deletion_status];
  const issueKey = audit.writeback?.issue_key || null;
  resultEl.innerHTML = `
    <section class="verdict ${escapeHtml(audit.deletion_status)}">
      <span class="eyebrow">Deletion status</span>
      <h2>${escapeHtml(audit.deletion_status)}</h2>
      <p>${escapeHtml(summary.headline || '')}</p>
      <p class="next-action"><strong>Next:</strong> ${escapeHtml(next || 'Review the findings.')}</p>
      <p class="muted">Findings: ${summary.finding_count || 0} · Remediation: ${summary.remediation_count || 0} · Verification: ${summary.verification_count || 0}</p>
      ${issueKey ? `<p class="muted">Receipt written to <a href="/browse/${escapeHtml(issueKey)}" target="_blank" rel="noreferrer">${escapeHtml(issueKey)}</a>.</p>` : '<p class="muted">Read-only audit (no issue writeback).</p>'}
      ${audit.verification ? `<p class="muted">Verification: <strong>${escapeHtml(audit.verification.verification_status)}</strong> (${audit.verification.summary?.passed || 0}/${audit.verification.summary?.total || 0} checks).</p>` : ''}
    </section>`;
}

async function runAudit(target) {
  const value = String(target || '').trim();
  if (!value) {
    setStatus('Enter a Jira issue key or deletion-request reference.', 'error');
    return;
  }
  runEl.disabled = true;
  resultEl.innerHTML = '';
  setStatus('Running evidence-backed audit…');
  try {
    const isIssue = ISSUE_KEY_RE.test(value.toUpperCase());
    const audit = await invoke('runAudit', {
      issueKey: isIssue ? value.toUpperCase() : null,
      requestRef: isIssue ? null : value,
    });
    renderAudit(audit);
    setStatus('Audit complete.', 'success');
  } catch (error) {
    setStatus(error?.message || 'Audit failed.', 'error');
  } finally {
    runEl.disabled = false;
  }
}

formEl?.addEventListener('submit', (event) => {
  event.preventDefault();
  runAudit(targetEl.value);
});

document.querySelectorAll('[data-quick-ref]').forEach((button) => {
  button.addEventListener('click', () => {
    targetEl.value = button.dataset.quickRef;
    runAudit(button.dataset.quickRef);
  });
});

async function loadContext() {
  try {
    const context = await view.getContext();
    projectKey =
      context?.extension?.project?.key || context?.projectKey || '';
    projectEl.textContent = projectKey
      ? `Project ${projectKey}`
      : 'Project context unavailable';
  } catch {
    projectEl.textContent = 'Project context unavailable';
  }
}

async function loadQueue() {
  if (!queueListEl) return;
  try {
    const response = await invoke('searchRemediationQueue', {});
    renderQueue(response);
  } catch (error) {
    if (queueLoadingEl) queueLoadingEl.hidden = true;
    queueListEl.innerHTML = `<div class="queue-empty">Remediation queue unavailable: ${escapeHtml(error?.message || error)}</div>`;
  }
}

loadContext();
loadQueue();
