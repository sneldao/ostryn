# Deletion-audit response template

Use this concise structure when summarizing an audit for an operator.

## Verdict

State `COMPLETE`, `INCOMPLETE`, or `NOT_APPLICABLE` and the evidence-backed headline.

## Evidence boundary

State the audit cutoff, checked systems, evidence item count, and the limitation that unconnected systems are outside the assessment.

## What the evidence contradicts or supports

Use bullets in this form:

- `FINDING` — operation, resource, system, evidence ID.
- `VERIFICATION` — operation, resource, system, evidence ID when present.

Do not expose direct personal identifiers. Use stable references and resource IDs.

## Required remediation

For `INCOMPLETE`, list the ordered remediation steps. Make clear that these are recommended work items, not actions the agent has performed.

## Verification required afterward

List the checks that must pass after remediation. Explain that a fresh audit is required before closure.

## Receipt integrity

Include the audit fingerprint, evidence bundle fingerprint, algorithm, and engine version when present. These fingerprints make the receipt tamper-evident for the canonical response payload; they do not prove facts outside the evidence boundary.

## Next safe action

Offer one of:

- rerun a read-only audit;
- create remediation work items after confirmation;
- inspect the stored audit on the issue;
- stop because the request is not deletion-related.
