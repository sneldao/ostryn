# Ostryn — Codegeist 2026 run sheet

> - **Status:** submission-ready pending final video swap. Forge production app `3.3.0` on all three sites (owner + both papa-account sites), strict FIT-verified Fly service healthy, Teamwork Graph connector module deployed, clean product repo published at https://github.com/udirobert/ostryn-product, and fresh 3.3.0 walkthrough (2:48, captions) recorded locally pending YouTube upload. Branch merged into `main`. See `docs/codegeist-submission-checklist.md` and `docs/evidence-live-canary/`.
> - **Deadline:** Tuesday, December 22, 2026 at 12:00pm PST (12:00 PT).
> - **Sibling candidate:** [`fondof`](../../fondof/docs/codegeist-2026.md). Build both in parallel, then submit the stronger one.

This document turns Ostryn's deletion-audit engine into a Codegeist submission without losing what makes it technically credible. It is the working run sheet for the next two weeks. Update it as decisions are made; do not let it drift into aspirational copy.

## 1. Submission thesis

**Category:** Apps for Business Teams — legal, support, privacy, and compliance operations.

**One-line pitch:** Ostryn audits whether a deletion request actually deleted the person's data, then turns the evidence into owned remediation work inside Jira Service Management and Jira.

**User:** a privacy operations lead, DPO, support-operations owner, or compliance analyst who closes deletion requests across several systems of record.

**Problem:** deletion workflows report `COMPLETE`, but personal data survives in replicas, exports, support attachments, analytics, backups, and active synchronization paths. The team closing the ticket usually cannot prove the state of those systems; they can only trust the workflow claim.

**Why this fits Codegeist:** the product is cross-system context turned into a decision and owned action. JSM/Jira already holds the request and the people responsible. Ostryn supplies the missing evidence layer.

**Non-negotiable product boundary:** Ostryn recommends and tracks remediation; it does not itself delete production data in the hackathon demo.

## 2. Eligibility and packaging constraints

Codegeist is not a normal demo hackathon. Treat these as hard acceptance criteria:

- Build an app on **Atlassian Forge**.
- Integrate at least one Atlassian product or platform capability: Jira, Confluence, Jira Service Management, Bitbucket, Teamwork Graph, or Rovo.
- Because Ostryn existed before the submission period, it must be **updated or rebuilt on Forge after October 27, 2026** and include a Forge manifest plus at least one Forge module.
- Judges must install the app through an installation link and run it in their own environment.
- Include setup instructions for every configuration step and external integration.
- Include a public YouTube demo video under five minutes.
- The demo must show the real app working end-to-end, not a hardcoded single path.

Official pages:

- [Hackathon overview](https://codegeist2026.devpost.com/)
- [Official rules](https://codegeist2026.devpost.com/rules)
- [Forge documentation](https://developer.atlassian.com/platform/forge/)
- [Forge Remote](https://developer.atlassian.com/platform/forge/remote/)
- [Forge app compatibility](https://developer.atlassian.com/platform/forge/app-compatibility/)
- [Teamwork Graph connectors](https://developer.atlassian.com/platform/forge/build-a-teamwork-graph-connector/)
- [Rovo modules](https://developer.atlassian.com/platform/forge/manifest-reference/modules/rovo-index/)

## 3. The demo slice to build

Do not port the whole HackerRank batch product. Build one sharp operational loop:

1. A synthetic data-subject deletion request arrives in Jira Service Management, or as a Jira issue in the judge site.
2. The issue says the deletion workflow is complete.
3. An agent opens the issue and runs **Audit deletion** from the Ostryn panel.
4. Forge invokes the Ostryn audit service through Forge Remote.
5. The service resolves the requester identity, reads the configured evidence connectors, reconstructs state at `audit_at`, applies the retention policy, and returns findings, remediation, and verification steps.
6. The Forge app writes the result back into Atlassian:
   - verdict and evidence summary on the issue;
   - remediation subtasks or linked work items with owners;
   - an audit receipt as a Confluence page or attachment-like document;
   - a comment explaining what is proven, what is uncertain, and what happens next.
7. A Rovo-invokable tool answers or triggers the same audit path for an agent operator.
8. If time allows, audit receipts and evidence metadata are ingested into Teamwork Graph so Rovo/search can reason over them with links back to the Jira work.

The intended hero verdict is **INCOMPLETE**: the ticket says complete, but evidence shows exposed analytics/support identifiers, a remaining search record, and an active synchronization path. A second control shows backup restore risk. That gives the video a clear before/after operational arc.

## 4. What already exists and what must be new

### Reuse — the technical moat

- `code/audit.py` — deterministic state reconstruction, policy application, remediation and verification-step assembly.
- `code/identity.py` — current and historical identity resolution.
- `code/evidence.py` — typed evidence observations across SQL, JSON, logs, PDFs, PNGs, and activity streams.
- `code/agent.py` + `code/tools.py` — agent investigation layer with deterministic engine agreement checks.
- `code/datasource.py` — pluggable datasource abstraction.
- Existing evaluation results — 100% status accuracy on the 32 labelled sample cases and strong field/evidence metrics. Use this as credibility evidence, not as the demo itself.

### Do not lead with

- The 518-row batch-output contract. That is proof of engine depth, not the Codegeist product experience.
- The Appwrite explorer. It is a useful reference UI, but judges should experience the product inside Jira/JSM.
- The original HackerRank dataset as the primary judge fixture. Keep it as regression evidence; create a smaller, purpose-built fictional Codegeist fixture pack.

### New for Codegeist

- A per-case HTTP service wrapper around the auditor. The current entry point is batch-oriented (`python3 code/main.py`); Codegeist needs a request/response API such as `POST /audit` accepting one case descriptor plus connector configuration and returning structured findings.
- A Forge app, probably under `forge/`, with:
  - `manifest.yml`;
  - an agent-facing Jira issue panel or equivalent internal operations surface;
  - trigger/function modules for issue-created or manual audit flows;
  - Forge Remote configuration for the audit service;
  - Custom UI or UI Kit static resources for the evidence/verdict panel.
- Atlassian writeback logic: comments, issue properties, subtasks/linked issues, and optional Confluence receipt creation.
- A synthetic connector bundle for judges.
- Seed/setup scripts that make a clean developer site demonstrable in minutes.

## 5. Reference architecture

```text
Jira Service Management / Jira issue
        │
        │ issue event or operator presses "Audit deletion"
        ▼
Forge app
  ├─ agent-facing issue panel: verdict, evidence, remediation state
  ├─ trigger/function: validates case and invokes audit
  ├─ Rovo/MCP actions: auditDeletionRequest, getAuditEvidence
  └─ optional graph:connector: audit receipts + evidence metadata
        │
        │ Forge Remote, signed/verified invocation
        ▼
Ostryn audit service
  ├─ identity resolution
  ├─ connector ingestion (SQLite/JSON/logs/activity/policy)
  ├─ deterministic state reconstruction
  ├─ policy engine
  └─ ordered findings → remediation → verification
        │
        ▼
Synthetic evidence bundle for judges
  ├─ SQL primary + reporting replica snapshots
  ├─ support/export JSON bundle
  ├─ service-log excerpt
  ├─ system-activity stream
  └─ deletion policy table
```

**Why Forge Remote:** the defensible engine is Python and evidence-heavy. Rewriting it inside Forge functions would be a shallow port and would consume the deadline. The Forge app should own Atlassian context, permissions, workflow, and presentation; the remote service should own audit computation.

**Remote-security requirement:** the service must verify Forge invocation tokens or another strong shared authentication mechanism. Do not expose an unauthenticated audit endpoint.

## 6. Atlassian surface decisions

### Internal, not customer-facing

Audit findings can expose sensitive personal-data locations. The main panel must be for licensed internal operators, not the external requester. Do not put the evidence inspector on the customer portal.

A Jira agent-facing panel is the safest primary surface. JSM portal modules may still be useful for capturing structured deletion-request metadata at intake, but they must not reveal internal evidence to the data subject.

### Product compatibility and installation shape

Use one primary Forge app for the Jira/JSM operational workflow. If Confluence receipts are in scope, declare Jira as the required app and Confluence as optional using Forge multi-app compatibility; multi-app compatibility is currently limited to Jira and Confluence on a single site. Do not assume that installing in Jira automatically makes Confluence content available — the installation and connection steps must be explicit.

Do not add Bitbucket modules or Bitbucket workspace scopes to this app. Current Forge packaging treats Jira/Confluence site scopes and Bitbucket workspace scopes as incompatible in one manifest, and Bitbucket is outside the core deletion-audit slice anyway.

Multi-product data access is not automatic. If Rovo actions or Confluence receipts are part of the demo, Gate 0 must prove that the same deployment can write the Jira issue result and create/read the connected Confluence receipt before any polished UI work begins.

### Event strategy

JSM requests are represented as Jira issues. Prefer a simple Jira issue-created/updated trigger or an explicit panel action for the first working version. JSM-specific events currently center on request types and service-desk configuration rather than every customer request lifecycle event, so do not make the plan depend on an unverified JSM event.

### Writeback hierarchy

Prioritize writebacks in this order:

1. **Issue comment** with verdict, concise evidence summary, and uncertainty.
2. **Issue property/entity property** for machine-readable audit state.
3. **Subtasks or linked work items** for remediation steps, assigned to system owners.
4. **Confluence audit receipt** for the complete evidence narrative.
5. **Teamwork Graph objects** for searchable audit receipts/evidence metadata.

The first two make the workflow real. The last two are differentiation and bonus-prize surface.

## 7. Teamwork Graph and Rovo strategy

Do not start here. Earn the core workflow first, then add bonuses.

### Teamwork Graph connector

Best-fit object model for the first pass:

- ingest audit receipts as `atlassian:document` objects;
- include receipt text, display name, URL, timestamps, and associations to the relevant Jira work item where supported;
- ingest evidence summaries as separate documents only if they are useful in search/Rovo;
- never ingest raw unnecessary personal data.

The graph story should be: **deletion requests, evidence, systems, owners, decisions, and outcomes become connected organizational memory.** The implementation should be minimal and honest.

Teamwork Graph connectors currently have additional setup friction: apps using graph modules must be installed into Jira, then an organization admin connects the connector through Atlassian Administration. That is acceptable for a bonus path, but it is another reason not to block the core demo on graph ingestion.

### Rovo / MCP actions

Expose a small set of actions rather than one vague chatbot:

| Tool/action | Purpose |
|---|---|
| `auditDeletionRequest` | Run an audit for an issue key/request id. |
| `getStoredAudit` | Return the latest audit receipt stored on a Jira issue without rerunning evidence evaluation. |
| `createRemediationPlan` | Create or update remediation work items from a verified audit. |

An MCP surface is useful because third-party agents can call the audit tools. A small `rovo:agent` is useful only if it has a clear operator prompt and calls these tools; do not add a thin persona with no extra capability.

Manifest notes for implementation:

- Rovo actions are Forge `action` modules; `rovo:mcp` references their keys in its `tools` list.
- An app can have at most one `rovo:mcp` module.
- Define `app.rovo` metadata from the start when using `rovo:mcp` or `rovo:skill`; it is already part of the manifest contract and becomes enforced for existing deployments as the preview requirements tighten.

### Marketplace bonus

Treat Marketplace submission as optional. Attempt it only after the install link, clean-site test, video, and Devpost draft are complete.

## 8. Judge-environment fixture pack

The clean-site story must work without private infrastructure or real personal data.

Build a fictional fixture pack under a clearly named directory such as `fixtures/codegeist/`:

- `deletion_requests.json` — three to five fictional cases, including one `COMPLETE`, one `INCOMPLETE`, and one `NOT_APPLICABLE` request.
- `identities.json` / `identity_history.json` — fictional identities only.
- `policy.json` — retention and tombstone rules.
- `evidence/sql/*.sql` — primary/replica snapshots.
- `evidence/json/*.json` — export/support bundles.
- `evidence/logs/*.log` — service-log excerpts.
- `activity.json` — synchronization, backup, restore, and audit events.
- `expected/` — regression expectations used in tests, never hidden from judges or presented as live truth.

Minimum connector coverage for credibility:

1. one SQL snapshot connector with replica drift;
2. one JSON export/support connector;
3. one service-log/activity connector.

A judge should be able to inspect the fixture and see that the verdict is actually derived from evidence. Do not seed a final verdict anywhere in the Forge app.

## 9. Privacy and safety rules for this adaptation

- Use fictional people and fictional tenant data in every demo, screenshot, video, and fixture.
- Minimize direct identifiers in Forge storage, Jira comments, Confluence receipts, Teamwork Graph payloads, logs, and analytics.
- Prefer case ids, hashes, resource ids, system ids, and short evidence excerpts over raw personal data.
- Never commit API keys, Atlassian tokens, Appwrite credentials, model keys, or real customer-like data.
- Declare every external egress domain in the Forge manifest.
- Keep automated remediation out of scope. Creating remediation work items is safe; deleting records is not part of the hackathon demo.
- Make uncertainty explicit. Evidence-supported state, absent evidence, and conflicting evidence are different outcomes.

## 10. Parallel-build schedule

This schedule assumes work starts December 9 and both Ostryn and fondof are built simultaneously. Adjust hours, not the gate order.

| Date | Ostryn milestone | Decision purpose |
|---|---|---|
| **Dec 9–10** | Create Forge app skeleton; verify install link on developer site; prove Jira/Confluence compatibility; extract one-case audit API locally; choose fixture schema. | Gate 0: prove both candidates can be installable Forge apps. |
| **Dec 11–12** | End-to-end vertical slice: issue panel button → remote audit → deterministic verdict → issue comment. Use one fixture case. | Gate 1: prove the core loop is real. |
| **Dec 13–14** | Add remediation subtasks/writeback, evidence panel, seeded demo data, and clean setup script. | Decision gate 1: compare against fondof using the rubric below. |
| **Dec 15–16** | Add one bonus surface, preferably Rovo/MCP actions or graph ingestion. Harden error states and judge setup. | Decide whether bonus work helps or endangers the core. |
| **Dec 17** | Feature freeze candidate. Complete official-criteria scorecard for both projects. | Select the primary submission unless both are clearly submission-ready. |
| **Dec 18–19** | Polish product copy, record demo video, test clean install twice. | Presentation and reliability become the work. |
| **Dec 20** | Complete Devpost draft, installation instructions, bonus writeups, public YouTube upload. | Full rehearsal as a judge. |
| **Dec 21** | Buffer for broken installation, permissions, video retakes, and submission text. | No new features. |
| **Dec 22 before 12:00pm PST** | Submit. | Leave margin for Devpost/YouTube failures. |

## 11. Dual-track selection rubric

Score Ostryn and fondof at each decision gate using the official judging criteria. Use evidence, not optimism.

| Criterion | Question to answer with evidence |
|---|---|
| Technological implementation | Does it install and run end-to-end in a clean Atlassian site? Is the audit genuinely computed from evidence? |
| Design | Does the operator experience feel native to Jira/JSM rather than an external dashboard pasted into an iframe? |
| Potential impact | Is the privacy/compliance pain concrete and credible? Does the demo show operational time or risk reduced? |
| Innovation/idea | Is evidence-based deletion assurance clearly different from workflow-status tracking and generic AI summarization? |
| Presentation | Can the whole story be understood in under three minutes with a visible before/after? |

Add two tie-breakers:

1. **Install reliability** — the project with the cleaner judge install wins.
2. **Bonus credibility** — the project with a working bonus surface beats one with a merely written bonus claim.

Decision rules:

- If one candidate is at least one point ahead on three of five official criteria at the Dec 14 gate, make it the lead.
- If both pass the Dec 17 feature-freeze gate, choose the one with the cleaner clean-site installation and stronger video narrative.
- Do not submit both unless both are substantially different, complete, and installation-tested. A weak second entry costs time better spent making the stronger entry win.

## 12. Verification checklist

Before calling the app submission-ready:

- [x] `forge deploy` and installation link work on a clean Atlassian developer site — proven twice: owner site `one-atlas-vkpd.atlassian.net` (Dec 10) and an independent second account/site `papasworkspace-25857694.atlassian.net` (Dec 18, see `docs/codegeist-judge-setup.md` §12).
- [x] Jira-required/Confluence-optional installation and connection steps are documented and tested; Confluence receipt page `4194305` verified in `SECOPS`.
- [x] Seeded demo data can be created without manual database edits — judge quickstart creates four plain Jira issues with DSR refs in the summary (`docs/codegeist-judge-setup.md` §3).
- [x] Manual audit from the issue panel returns a verdict computed by the Python engine — re-verified Dec 18 on Forge v2 with `DSR-2026-0011` → `INCOMPLETE` on `PLAT-33510`.
- [x] Documented manual path works in the judge environment; issue-text detection accepts `DSR-####-####`, requester email, or legacy `case_NNN`.
- [x] `COMPLETE`, `INCOMPLETE`, and `NOT_APPLICABLE` cases render differently and correctly (controls `DSR-2026-0014` / `DSR-2026-0001` / `DSR-2026-0533`).
- [x] A finding cites evidence available at or before `audit_at`; later evidence does not leak into the answer (covered by `tests/test_codegeist_service.py`).
- [x] Remediation work items are created once, not duplicated on retry (`PLAT-33514`–`PLAT-33517`, idempotent reuse verified).
- [x] Forge Remote rejects unauthenticated or incorrectly signed calls — live-verified: unauthenticated `POST /v1/audits` returns 401 with `OSTRYN_REQUIRE_AUTH=true`.
- [x] No real personal data or secrets appear in fixtures, logs, screenshots, or video — gitleaks pre-commit hook passes; `.env`, premortem, and `expected_statuses.json` are gitignored/untracked.
- [x] Existing HackerRank regression path still runs: `python3 code/main.py --offline` (518 rows) and the sample evaluator (status accuracy 1.0, step F1 0.9608) — re-run Dec 18.
- [x] The video shows the live audit, evidence, writeback, and Rovo bonus; a separate judge quickstart documents installation (Dec 18 Devpost edit).

## 13. Submission copy skeleton

> Superseded: the live copy is the Devpost submission (edited Dec 18, 2026 with the judge quickstart and independent-install proof). Kept below as the original template.

> Ostryn is a deletion-assurance agent for privacy, legal, and support operations. A deletion request may be marked complete while personal data survives in replicas, exports, support attachments, backups, and synchronization paths. Ostryn reconstructs the state of those systems from evidence, applies the organization's retention policy, and writes the resulting findings, remediation work, and verification receipt back into Jira Service Management, Jira, and Confluence.
>
> The app is built on Atlassian Forge. It uses [Jira/JSM modules], Forge Remote, [Rovo/MCP actions], and [Teamwork Graph integration]. The deterministic audit engine resolves current and historical identifiers, reads evidence connectors, reconstructs state at the audit timestamp, and produces ordered findings, remediation, and verification steps. The demo uses only fictional data.

## 14. Risks and kill criteria

| Risk | Mitigation / kill rule |
|---|---|
| Multi-product setup does not work as expected | Prove Jira-required/Confluence-optional compatibility in Gate 0. If Confluence connectivity is unreliable, keep the receipt as a Jira attachment/comment and do not block the core audit loop. |
| Per-case service extraction takes too long | If no local `POST /audit` equivalent works by Dec 11, reduce scope to a deterministic offline engine invoked through a controlled adapter, or drop Ostryn behind fondof. |
| JSM-specific UX becomes a time sink | Use a Jira issue panel and document the JSM workflow conceptually. Do not depend on portal customization for the core demo. |
| Teamwork Graph setup consumes the core build | Graph is stretch. Cut it before cutting writeback or installation quality. |
| PII/privacy optics hurt the demo | Use explicit fictional-data framing and minimized receipts. If the demo appears to leak sensitive data, it fails regardless of functionality. |
| Demo looks hardcoded | Show fixture files and at least two contrasting cases. Include one `NOT_APPLICABLE` or `COMPLETE` case, not only the hero failure. |
| Forge Remote auth/setup is too complex for judges | Provide a deployed default service plus exact setup instructions. Judges should not need to run the Python service locally. |

## 15. Post-submission actions

1. Keep the Fly service and production Forge installation healthy through judging.
2. Test the public installation link from a second independent judge-like site/account if possible.
3. Monitor the public video and Devpost page for broken embeds or copy drift.
4. Edit the Devpost submission before the deadline if judge instructions or validation evidence improve.
5. Do not begin new feature work unless it directly fixes a judge-facing defect.

## 16. Current implementation snapshot

Snapshot as of December 9 implementation checkpoint:

### Implemented locally

- `code/codegeist_audit.py` — per-case deterministic audit contract with minimized subject identifiers, ordered steps, resource treatments, summary counts, evidence-manifest metadata, canonical receipt fingerprints, and a tamper-evident workspace-bundle fingerprint.
- `service/main.py` — FastAPI boundary with `GET /healthz`, `GET /v1/demo-cases`, `GET /v1/evidence-boundary`, `POST /v1/audits`, and `GET /v1/audits/{case_id}`. Audit endpoints accept a shared service token through `x-ostryn-service-token` or a local bearer token when `OSTRYN_CODEGEIST_TOKEN` is configured; strict production auth can fail closed through `OSTRYN_REQUIRE_AUTH=true`.
- `fixtures/codegeist/` — curated demo-request manifest plus offline vision/intent caches. Demo requests are addressed operator-side by `request_ref` (`DSR-2026-0011` hero — workflow says COMPLETE while search, analytics, support, and sync evidence disagree; `DSR-2026-0014` restore-risk, `DSR-2026-0001` complete, `DSR-2026-0533` not-applicable) or the fictional requester email; legacy `case_NNN` ids still resolve. Expected verdicts live only in gitignored `fixtures/codegeist/expected_statuses.json` (regression tests) and are never exposed by the demo API or the public repo. The evidence bundle remains the fictional synthetic dataset, and this repository-packaged limitation is disclosed on the app's evidence boundary.
- `forge/manifest.yml` — Jira issue panel, audit/stored-audit/remediation actions, one `rovo:mcp` module, a reusable `rovo:skill`, an initial `rovo:agent`, Forge Remote declaration hardcoded to the deployed Fly service, Jira-required/Confluence-optional compatibility, and current Rovo metadata.
- `forge/src/index.js` — remote audit and demo-case invocation, issue-summary/description deletion-request identifier detection, Jira comment receipt creation/update, optional Confluence receipt creation/update, resumable/idempotent remediation work-item creation, remediation labels and acceptance criteria, receipt fingerprint writeback, machine-readable issue-property persistence, stored-audit reload, re-audit comparison metadata, and current-issue-aware Rovo action handlers.
- `forge/static/panel/` — evidence-dossier panel prototype with curated scenario picker, verdict, counts, receipt/evidence fingerprints, evidence-boundary language, remediation-work action, ordered findings/remediation/verification phases, stored-audit loading, and re-audit comparison display.
- `Dockerfile.codegeist`, `.dockerignore`, and `fly.toml` — slimmed remote-build deployment packaging for the Python service without local secrets, virtualenvs, node modules, run artifacts, or unused LLM/Appwrite dependencies. The image defaults to strict auth; Fly is configured for one always-on shared-cpu machine with 512MB memory and `/healthz` checks.

### Trust and competition documents

- `docs/codegeist-competitive-analysis.md` — winner patterns, Marketplace differentiation, and frontrunner bar.
- `docs/codegeist-security-architecture.md` — data flow, minimization, receipt integrity, strict-auth deployment, and honest prototype limitations.
- `docs/codegeist-premortem.md` — private gitignored loss analysis and corrective-action register.
- `docs/codegeist-judge-setup.md` — working clean-site judge instructions; Forge app ID, installation link, validated Confluence space, validated project keys, and real-site evidence are now recorded.
- `docs/codegeist-demo-script.md` — sub-five-minute video script designed to complete the operational loop in the first three minutes.
- `docs/codegeist-submission-checklist.md` — verified hard-gate checklist and current readiness verdict.

### Verified locally

- Dec 22 WS1/WS2 validation: 48 Python tests passing (FIT verification/auth, connector framework, SQLite sandbox closure loop, workspace examples, service/HTTP), 5 Node tests passing, `node --check`, panel build, and `forge lint` clean. Live Fly/Forge production deployed from `8143c98`; strict FIT (`OSTRYN_REQUIRE_FIT=true`) and the built-in workspace closure flip (`INCOMPLETE -> COMPLETE`, verification PASS 3/3) passed on the owner site and independent `papajams` site (`docs/evidence-live-canary/`).
- `.venv/bin/python -m unittest tests.test_codegeist_service tests.test_codegeist_http`: 20/20 passing (re-run Dec 18), including deterministic receipt hashes, evidence cutoff checks, curated demo statuses, request-ref/email resolution, demo-case HTTP contract without seeded expectations, evidence-boundary fingerprinting, strict-auth behavior, and response minimization.
- Earlier local HTTP smoke test: health 200, unknown cases return 404. With `OSTRYN_CODEGEIST_TOKEN` configured, missing/wrong tokens return 401 and both the Forge custom header and bearer token return 200. The hero case is now `case_11` with `evidence_03`.
- `npm run build` in `forge/`: panel bundle builds successfully.
- `node --check src/index.js` and `node --check static/panel/src/index.js`: pass; direct module import also succeeds after adding a Forge resolver CommonJS interop shim.
- Manifest validates against the `@forge/cli` 16.2.0 schema (ajv) with zero errors except the documented `app.rovo` lag (`AppSchema` has `additionalProperties: false` and no `rovo` property; the current Rovo docs require the field). Production deploys therefore use `--no-verify` for that field only; server-side manifest validation accepted it (Dec 10 and Dec 18 deploys).
- Original regression path: `.venv/bin/python code/main.py --offline` wrote 518 rows; sample evaluator still reports status accuracy 1.0, step F1 0.9608, evidence accuracy 0.9793; schema validator reports 0 problems.

### Deployment proven

- Production Fly hosting for the Python audit service: `https://ostryn-codegeist.fly.dev`. Verified unauthenticated `/healthz` 200, strict-auth 401s (fail-closed with `OSTRYN_REQUIRE_AUTH=true`), authenticated demo cases, evidence boundary, hero audit creation, and stored audit retrieval. Image size reported by the remote build: 47MB. Redeployed Dec 18 with request-ref support; `auto_stop_machines="off"`, `min_machines_running=1`, 15s `/healthz` checks. Ops runbook: `docs/codegeist-ops-runbook.md`.
- Forge production deployment version 2 (Dec 18): `forge login -u ungethe@gmail.com --read-token --non-interactive` + `forge deploy -e production --no-verify`; encrypted `OSTRYN_SERVICE_TOKEN` intact; sharing link live.

### December 10 real-site validation checkpoint

Validated against `one-atlas-vkpd.atlassian.net` in project `PLAT`:

- Hero `PLAT-33510` / `case_11`: real panel run returned `INCOMPLETE`, four findings, evidence `evidence_03`, audit hash prefix `4022e4f7c7092889`; Jira comment `84900` and issue property `ostrynAudit` verified.
- Remediation: `PLAT-33514` through `PLAT-33517` created with acceptance criteria and fictional-data warning; repeated panel and Rovo attempts reused them without duplicates.
- Controls: `PLAT-33511` / `case_14` incomplete restore risk, `PLAT-33512` / `case_01` complete, `PLAT-33513` / `case_533` not applicable.
- Confluence: `OSTRYN_CONFLUENCE_SPACE_ID=1867776`; receipt page `4194305` in `SECOPS` contains verdict, evidence, hashes, and warning.
- Rovo: `Ostryn auditor` was discoverable, read the stored audit, performed a fresh read-only audit, explained the evidence boundary, required platform confirmation for the remediation action, and reported idempotent reuse.
- MCP: `Audit deletion request` was visible in Rovo Studio connected-app tools and added to a draft custom validation agent.
- Distribution: sharing with anyone is enabled and the installation link is in `docs/codegeist-judge-setup.md` / `docs/codegeist-devpost-draft.md`; the install landing page loads with correct permission disclosure.

Submission status: **submitted on Devpost** at https://devpost.com/software/ostryn and edited through Dec 22, 2026 with judge quickstart, connectors, measured metrics, cold-read findings, and live validation evidence. Final deployed state is Forge app `3.3.0` with strict FIT enforcement (`OSTRYN_REQUIRE_FIT=true`), built-in `INCOMPLETE -> COMPLETE` workspace closure proof (verification PASS 3/3), project-page audit queue, Rovo/MCP `verify-remediation`, workflow verification gate, and enabled Teamwork Graph `graph:connector` module; all three installed sites (`one-atlas-vkpd`, `papajams`, `papasworkspace-25857694`) are Version 3 / Up-to-date. A fresh 2:48 captioned 3.3.0 walkthrough is recorded locally; uploading it to YouTube and swapping the Devpost/docs link is the remaining final submission step (owner handling video). Remaining known limitations: Teamwork Graph live org-admin connection/ingestion validation is pending (module deployed; panel degrades cleanly); customer-hosted live connectors are implemented and tested locally but not configured for a live tenant; judge demo evidence is a fictional repository-packaged workspace (disclosed as the evidence boundary); workflow gate is unit-tested but not attached to a live transition; human cold read and real operator pilot are pending (4/4 synthetic cold readers and internal automated baseline only).

### Not yet proven live (deliberately out of scope for final submission)

- Teamwork Graph live org-admin connection and end-to-end ingestion/search validation; the `graph:connector` module and handlers are deployed, but no org-admin-connected tenant has been validated.
- Customer-hosted live tenant configuration; the SQLite sandbox, Postgres, S3-compatible, HTTP/JSON, and workspace connectors are implemented and tested locally, but the judge demo evidence workspace remains repository-packaged fictional data, disclosed as the evidence boundary.
- Human cold read (n≥10) and real operator/design-partner pilot; only 4/4 synthetic cold readers and an internal automated baseline exist.
- Attaching the workflow verification gate to a live Jira transition in the validation site; the decision logic is unit-tested.

### Local run commands

```bash
# audit service
python3 -m venv .venv
.venv/bin/pip install -r requirements-codegeist.txt
.venv/bin/uvicorn service.main:app --host 127.0.0.1 --port 8787

# Forge panel build; use Node 22 or 24, not the machine-default Node 26
cd forge
nvm use 24
npm install
npm run build
```

When authentication is available, the intended Forge setup is:

```bash
cd forge
npx forge login
export OSTRYN_SERVICE_BASE_URL=https://<deployed-audit-service>
npx forge register   # first time only; then commit the generated app id
npx forge deploy
npx forge variables set OSTRYN_SERVICE_TOKEN <shared-service-token>
npx forge variables set OSTRYN_CONFLUENCE_SPACE_ID <optional-receipt-space-id>
npx forge install
```

Do not commit the service token. The service must be deployed with the same token in `OSTRYN_CODEGEIST_TOKEN`. `OSTRYN_CONFLUENCE_SPACE_ID` is optional; when it is absent, the Jira audit path still runs and Confluence receipt writeback remains disabled.

## Decision log

| Date | Decision | Reason |
|---|---|---|
| 2026-12-09 | Ostryn enters the Codegeist dual-track build alongside fondof. | Strong business-team fit, non-trivial evidence engine, clear JSM/Jira workflow. |
| 2026-12-09 | Primary Forge topology is Jira-required/Confluence-optional, with no Bitbucket modules or workspace scopes. | The operational workflow is anchored in Jira/JSM, Confluence receipts are optional writeback, and current Forge packaging does not mix site and Bitbucket workspace scopes in one manifest. |
| 2026-12-09 | The first remote contract is a minimized per-case deterministic audit rather than a full batch port. | This preserves the engine moat while fitting Forge Remote latency, privacy, and judge-demo constraints. |
| 2026-12-09 | The first Forge slice uses an issue panel plus explicit writeback actions before event-driven automation or graph ingestion. | Manual trigger is the smallest real operational loop; optional remediation and Confluence writebacks remain operator-controlled rather than automatic side effects. |
| 2026-12-09 | `app.rovo` metadata remains in the manifest even though the locally pinned Forge CLI 16.0.0 schema rejects it. | The official November 2026 Rovo MCP documentation defines the field; CLI 16.1.0 is only two days old today, so upgrading immediately conflicts with the dependency-age safety rule. |
| 2026-12-09 | Forge deploy/install is explicitly deferred until the user authenticates the CLI. | Local implementation can proceed without touching Atlassian credentials, but the installation link is now the critical path. |
| 2026-12-09 | Confluence receipts are optional runtime writeback controlled by `OSTRYN_CONFLUENCE_SPACE_ID`. | This preserves the Jira-only fallback while creating a concrete multi-product path once the app connection can be tested. |
| 2026-12-09 | Remediation work creation is explicit, resumable, and idempotent rather than automatic on every audit. | Operators keep control over write side effects, while stored fingerprints prevent duplicate work items across retries. |
| 2026-12-09 | The curated hero is `case_11`, with `case_14` as the restore-risk control. | A four-system contradiction of a COMPLETE claim is much closer to the deletion-assurance thesis than the original single-finding `case_10` demo. |
| 2026-12-09 | Audit responses now carry a versioned canonical receipt with request, evidence-bundle, and audit SHA-256 fingerprints. | This directly addresses auditability and makes the product’s evidence boundary visible without exposing underlying personal identifiers. |
| 2026-12-09 | Rovo breadth is implemented as agent + reusable skill + read-only audit action + confirmation-gated remediation action. | This makes Best Agents/MCP support part of the product workflow rather than a checkbox, while preserving human control over consequential work. |
| 2026-12-09 | The evidence workspace itself is fingerprinted and exposed through `/v1/evidence-boundary`. | A receipt is more credible when judges can distinguish cited-evidence integrity from the integrity of the whole synthetic input workspace. |
| 2026-12-09 | Re-audit comparison is stored and rendered rather than replacing the prior receipt silently. | Closure verification must show whether status, counts, and fingerprints changed instead of hiding audit history. |
| 2026-12-09 | Fly.io is the intended audit-service host, using a remote builder and one small always-on machine. | Docker is absent and disk/CPU are constrained locally; the upload context is only a few MB, and remote build avoids local image-building cost while keeping the judge demo available. |
| 2026-12-09 | Audit service deployed to Fly.io at `https://ostryn-codegeist.fly.dev` with strict shared-token auth. | Remote build avoided local Docker and produced a small 47MB image; unauthenticated `/healthz`, wrong-token 401s, authenticated demo cases, evidence boundary, and `case_11` audit retrieval all verified. |
| 2026-12-09 | Forge app registered and production-deployed with app ID `382b4bcf-f2cf-4b5b-ac59-3e127033086a`; encrypted production service token configured. | Server-side deployment accepted the current Rovo metadata when using `--no-verify` solely to bypass the stale client schema, so the Rovo agent/skill/MCP surface remains intact. |
| 2026-12-09 | Demo site provisioned and production install completed on `one-atlas-vkpd.atlassian.net` for Jira and Confluence. | Installation is version 2/up-to-date; browser-authenticated panel, writeback, remediation, and Rovo validation are the next critical-path items. |
| 2026-12-10 | Live Jira/Confluence/Rovo validation completed and sharing link generated. | Real-site behavior now supports the submission story; remaining blockers are presentation and independent install proof rather than core product existence. |
| 2026-12-10 | Devpost submission completed with the 1:45 public captioned video and Best app with Atlassian MCP bonus selection. | The submission is now live and editable until the deadline; remaining product risk is independent install proof rather than missing core evidence. |
| 2026-12-18 | Independent install proven from a second Atlassian account (`papaandthejimjams@gmail.com`) on a fresh site (`papasworkspace-25857694.atlassian.net`): Jira required + Confluence connected, version up to date. Evidence in `docs/evidence-independent-install/`. | Closes the stage-one pass/fail install risk with judge-like evidence. |
| 2026-12-18 | Demo intake re-keyed to operator-facing request references (`DSR-####-####`) and fictional requester emails; legacy `case_NNN` ids still accepted. Expected verdicts moved out of the public repo into gitignored `fixtures/codegeist/expected_statuses.json` (regression-only). Panel picker no longer pre-displays verdicts. 20/20 service/HTTP tests pass; audit service redeployed to Fly with strict auth. | Removes "answers ship with the demo" optics and makes the Jira entry point look like real request intake instead of a benchmark case id. |
| 2026-12-18 | Forge CLI upgraded to 16.2.0; manifest validates against the 16.2.0 schema except the documented `app.rovo` lag (docs require the field; server accepted it on the production deploy). | Redeploying the Forge app (owner `forge login` required) will publish the DSR intake to the installed app. |
| 2026-12-18 | Forge app redeployed to production as version 2 (owner token login via `forge login --read-token`); `forge deploy -e production --no-verify` (the `--no-verify` covers only the `app.rovo` client-schema lag — server-side manifest validation passed). Verified live on `one-atlas-vkpd` `PLAT-33510`: panel intake `DSR-2026-0011` → `INCOMPLETE`, 4 findings / 4 remediation / 6 verification, Jira receipt comment + Confluence receipt page 4194305 updated, re-audit comparison "unchanged". Screenshot: `docs/evidence-independent-install/08-panel-dsr-audit.png`. | DSR intake is now live for judges on fresh installs; installed sites auto-updated to version 2. |
| 2026-12-22 | WS1/WS2 slice deployed from `8143c98`: connector framework + SQLite sandbox, closed-loop verification/history, FIT-verified Forge Remote auth (`OSTRYN_REQUIRE_FIT=true`), plain-language panel with closure gate, and built-in incomplete/remediated workspace examples. Live owner/independent canaries passed strict FIT preflight and the closure demo (verification PASS 3/3). | Shifts the demo from static claims to inspectable evidence with a reproducible remediation-to-verification loop and Atlassian-signed auth; full evidence in `docs/evidence-live-canary/`. |
| 2026-12-22 | Forge app `3.3.0` finalized with graph:connector enabled, project-page queue validated on owner and independent sites, clean product repo published, cold-read/pilot docs added, and fresh 3.3.0 walkthrough recorded. | Closes the remaining launch work; only the public video upload/link swap and final Devpost save remain. |
