# Ostryn Codegeist security and privacy architecture

> Working document for judge-facing setup and Devpost copy. Last updated: 2026-12-09.

## 1. Product boundary

Ostryn is an evidence-backed deletion-assurance prototype. It **does not delete, redact, anonymize, restore, or modify production business records**. It evaluates supplied evidence, writes audit receipts into Atlassian, and can create remediation work items for people who own the systems of record.

The demo uses fictional people, fictional tenants, and synthetic evidence.

## 2. Runtime data flow

1. A Jira operator or Rovo agent invokes the Ostryn Forge app.
2. The Forge function sends an operator-facing deletion-request reference (`DSR-####-####`, the fictional requester email, or a legacy internal case id) to the Ostryn audit service through Forge Remote; the service resolves it inside the configured fictional evidence workspace.
3. The audit service evaluates the configured synthetic evidence bundle and returns a minimized audit assessment. `/v1/evidence-boundary` separately exposes the synthetic workspace composition and fingerprint.
4. The Forge app writes the assessment back to Jira:
   - human-readable comment receipt;
   - machine-readable issue property used by the panel;
   - optional Confluence receipt page when configured;
   - optional remediation work items after explicit operator action.

## 3. What leaves Atlassian

The following leaves the Atlassian site for the remote audit service:

- the selected fictional demo request reference (DSR ref / requester email); never raw request text;
- the current Jira issue key when supplied for correlation.

The service does **not** need or receive Jira issue contents, comments, attachments, customer account data, or Atlassian user profiles for the current demo path.

## 4. What the service returns

The response is intentionally minimized:

- status, ordered findings/remediation/verification steps;
- stable synthetic subject reference such as `user_10`, never requester email, phone, name, or free-text request;
- resource IDs, system IDs, treatment requirements, and evidence IDs;
- evidence metadata: origin, capture time, fixture-relative path, byte count, media type, and SHA-256 hash;
- canonical receipt fingerprints.

Direct personal identifiers from the underlying synthetic evidence are not serialized into the audit API response.

## 5. Receipt integrity model

The audit response has a versioned contract, three receipt fingerprints, and a separate workspace fingerprint:

- `request_hash` — canonical request metadata such as case ID and timestamps;
- `evidence_bundle_hash` — canonical list of cited evidence IDs, evidence-file hashes, and capture times;
- `audit_hash` — canonical audit payload before the integrity object is added;
- `assessment_scope.workspace_bundle.workspace_bundle_hash` — canonical hash of the synthetic control tables, evidence manifest, evidence object bytes, and curated demo metadata/caches. Generated outputs are excluded.

Canonicalization is UTF-8 JSON with sorted object keys and compact separators. These fingerprints make the receipt tamper-evident for the response payload and cited fixture evidence. They do **not** prove facts outside the evidence boundary.

Correct language:

> Evidence supports the deletion assessment within the connected evidence boundary.

Avoid:

> Ostryn proves all data is everywhere deleted.

## 6. Service authentication

Local development may run without a token for convenience.

Production/demo deployment must set both:

- `OSTRYN_REQUIRE_AUTH=true`
- `OSTRYN_CODEGEIST_TOKEN=<strong random token>`

The same token must be configured in Forge as `OSTRYN_SERVICE_TOKEN`. The service accepts either:

- `x-ostryn-service-token: <token>` (the Forge path), or
- `Authorization: Bearer <token>` (manual testing).

If strict auth is enabled and the server token is absent, audit endpoints return 503 rather than silently running open. `Dockerfile.codegeist` sets `OSTRYN_REQUIRE_AUTH=true` by default.

## 7. Atlassian-side storage

The Forge app stores audit receipts in a Jira issue property named `ostrynAudit`. Large raw resource details may be omitted before storage. Stored data is still minimized: no direct requester identifiers or request text are intentionally stored by the app.

The app may create or update:

- Jira comments on the audited issue;
- Jira remediation issues linked or parented to the audited issue;
- one optional Confluence receipt page per issue when a space ID is configured.

Retention and deletion of Forge/Atlassian-hosted data follow Atlassian platform behavior. A production version should add explicit retention and uninstall cleanup behavior before Marketplace publication.

## 8. Operational safety boundaries

- Audit invocation through Rovo/MCP is read-only (`GET`).
- Remediation creation is a separate consequential action (`UPDATE`).
- The Rovo skill instructs the agent to ask for explicit confirmation before creating remediation work.
- Remediation issues instruct humans to use owning-system processes and then rerun verification; they are not deletion authority.
- Demo content must remain fictional and minimized in screenshots, videos, comments, and receipts.

## 9. Known prototype limitations

These must be represented honestly:

- The current evidence bundle is synthetic and repository-packaged, not a live production connector mesh.
- The remote audit service is a hackathon deployment boundary, not a hardened multi-tenant SaaS control plane.
- Shared-token authentication is sufficient for the demo but not a production key-management design.
- There is no customer-managed policy editor, tenant-specific connector configuration UI, or post-remediation live connector verification integration yet. Re-audit comparison is implemented, but the demo evidence workspace is static.
- Teamwork Graph ingestion is not implemented.

## 10. Hardening done for the Codegeist slice

- Slimmed the remote-service dependency set to the modules needed by the deterministic offline evidence path.
- Added strict-production-auth mode.
- Added request IDs on HTTP responses.
- Added deterministic receipt/evidence hashing plus workspace-bundle fingerprinting.
- Added contract tests for minimization, deterministic fingerprints, workspace fingerprint exposure, curated demo statuses, and evidence cutoff ordering.
- Added explicit evidence-boundary language to the API, panel, comments, and receipts.
