# Ostryn Codegeist Devpost draft

> Public submission copy as submitted on Devpost. Do not include service tokens, local paths, private premortem content, or real personal data.

## Tagline

Evidence-backed deletion assurance inside Jira: prove what still exists, create owned remediation, and close requests with tamper-evident receipts.

## Category and bonus prizes

- Category: **Apps for Business Teams**
- Bonus prize selected: **Best app with Atlassian MCP**
- Rovo agent behavior is implemented and validated, although Devpost allowed only one bonus-prize selection.

## Short description

Ostryn audits whether a deletion request actually succeeded across systems of record. It compares the workflow claim against time-bounded evidence, identifies remaining records and recreation risks, writes an evidence-backed receipt back to Jira, and creates ordered remediation work without taking production-delete authority.

Not a PII scanner. Deletion assurance across systems of record and recreation paths.

## Inspiration

Privacy, legal, compliance, and support teams close deletion requests in workflow tools, but deletion actually happens — or fails — across analytics platforms, support systems, search indexes, exports, backups, replicas, and synchronization paths. The ticket can say `COMPLETE` while personal data is still present or can be recreated by an active process.

A privacy operations lead closing dozens of deletion requests a month signs off each one on a status field. The operational gap is not a lack of another dashboard. It is the difference between "the workflow said complete" and "here is the evidence, its hash, and the open remediation" at the moment a team decides whether a request can be closed.

The cost of a false sign-off is concrete (illustrative scenario math, not a customer claim): one request closed on a workflow claim while personal data survives in a replica, export, or backup typically resurfaces as a reopened request, a regulator evidence hunt across systems that were never checked, and remediation performed under time pressure instead of plan. Ostryn moves that discovery to the sign-off moment: the audit runs from the issue itself (a deletion-request reference in the summary is detected automatically and audited on panel open), and an incomplete verdict becomes owned remediation work with verification criteria before anyone closes the ticket.

## What it does

Ostryn adds a deletion-audit panel to Jira issues. When an issue carries a deletion-request reference and has no stored audit yet, the panel runs the audit automatically on open (remediation work is never created automatically). For a deletion request, it:

1. resolves current and historical subject identifiers inside a defined evidence workspace;
2. reconstructs the state of records and data flows at the request's audit timestamp;
3. applies deletion, redaction, anonymization, retention, and account-tombstone policy;
4. detects remaining records, exposed identifiers, active synchronization paths, and restore risks;
5. returns a verdict of `INCOMPLETE`, `COMPLETE`, or `NOT_APPLICABLE` with ordered findings, remediation, and verification steps;
6. writes a minimized audit receipt back to the Jira issue;
7. creates or resumes idempotent remediation work items for incomplete audits; and
8. produces canonical SHA-256 receipt fingerprints for the audit, cited evidence bundle, and evidence workspace boundary.

The demo includes four judge-runnable fictional scenarios, addressed by request reference (e.g. `DSR-2026-0011`) in the issue text or via the panel's scenario picker:

- `DSR-2026-0011` — a hero case where the workflow says complete but four systems contradict it;
- `DSR-2026-0014` — a restore-risk case where deletion can be undone by a backup path;
- `DSR-2026-0001` — a complete control; and
- `DSR-2026-0533` — a not-applicable control where the user did not authorize deletion.

Ostryn recommends and tracks remediation. It does **not** delete production records.

## How it meets the Forge technology requirement

Ostryn is implemented as an Atlassian Forge app with:

- a **Jira issue panel** for the operator-facing audit workflow;
- **Forge Remote** integration with the deletion-audit service;
- Jira writeback through issue comments, issue properties, remediation work items, and issue links;
- optional Confluence audit-receipt pages;
- a **Rovo agent** for evidence-boundary-aware audit assistance;
- a reusable **Rovo skill** encoding the audit-review workflow;
- read-only versus consequential **Rovo actions**; and
- a **rovo:mcp** module exposing narrow audit, stored-receipt, and remediation-planning tools to agents.

The remote audit service uses authenticated access and strict fail-closed token validation. The demo workspace contains only fictional data.

## Why it is different

Ostryn is not a PII scanner for Jira or Confluence content. It is deletion assurance across systems of record and recreation paths.
The questions it answers are:

- Did deletion actually happen where the data lives?
- Can sync, export, indexing, backup, or restore paths recreate the data?
- What remediation must happen first, who owns it, and what verification must pass before closure?

That makes the output operational rather than observational: evidence-backed findings become owned Jira work and verification criteria.

## Technical implementation

The audit engine is deterministic and evidence-centered. It:

- resolves current and historical identifiers rather than relying only on the email in the request;
- treats workflow statuses and activity completion messages as claims, not proof;
- enforces each case's evidence cutoff;
- reads heterogeneous evidence such as SQL snapshots, JSON, logs, PDFs, images, and activity records;
- applies policy-dependent treatments including delete, redact, anonymize, retain, and account tombstone;
- orders containment and restoration-blocking before dependent record remediation;
- separates findings supported by cited evidence from future remediation and verification steps; and
- serializes a minimized, versioned audit contract with canonical integrity fingerprints.

The original benchmark evaluation of the engine reached 100% deletion-status accuracy on the labelled 32-case sample, with strong step-level and evidence-citation metrics. That benchmark is not the product demo; it is evidence that the underlying reconstruction engine is non-trivial and testable. Every verdict the app produces is deterministic and reproducible from its cited evidence bundle.

## Judge-runnable evidence workspaces (bring your own)

The app ships with a curated fictional workspace, and it also accepts **your own**: paste a workspace bundle (JSON: control tables + text evidence files, under 200 KB) into the panel's "Bring your own evidence workspace" section, name any request in it, and the same deterministic engine audits it end-to-end. A template with three worked examples (incomplete with an active data flow, complete, not-applicable) is in the judge setup guide. Every workspace is fingerprinted (SHA-256 over tables + file bytes), and the fingerprint appears on the receipt.

## Verifiable without trusting us

The audit engine is deterministic. That means the remote service's answer is not a claim you must accept: `python3 code/verify_workspace.py --bundle workspace.json --case case_9001 --receipt receipt.json` recomputes the verdict, ordered steps, and audit hash from the evidence bundle alone and compares. Exit 0 = the receipt reproduces exactly. The receipt carries the audit hash, per-file evidence hashes, and the workspace bundle hash, so anyone holding the bundle can check the service's work independently.

**What leaves Atlassian:** the Forge app sends the request descriptor and the workspace bundle to the audit service over Forge Remote's signed invocation; the service returns a minimized receipt (stable references, resource and evidence IDs, no direct identifiers). Nothing is persisted server-side beyond a short-lived in-process cache; deleting the Jira issue deletes the stored receipt. Token auth fails closed if the service token is not configured. The tradeoff is named deliberately: Forge Remote keeps the deterministic engine testable and versioned outside the Forge function runtime, and the verification command above makes that boundary auditable rather than trusted.

## Trust, privacy, and safety posture

- Demo evidence is fictional.
- Direct identifiers are minimized in receipts and agent output.
- The evidence boundary is explicit: Ostryn reports what the configured evidence supports rather than claiming universal proof.
- Cited evidence includes file hashes, media types, capture metadata, and bundle fingerprints.
- The remote service requires a shared token and can fail closed if token configuration is missing.
- Read-only audit actions are separated from remediation creation.
- Remediation creation is operator-triggered and idempotent; Ostryn does not receive authority to delete production data.

## Real-site validation evidence

The production Forge app was validated on a live Atlassian Cloud demo site, and the public installation link was additionally installed from a **second, independent Atlassian account** (`papaandthejimjams@gmail.com`) on a fresh site (`papasworkspace-25857694.atlassian.net`) on December 18, 2026 — admin console shows the app installed with Jira (required) + Confluence connections, version up to date:

- the hero `DSR-2026-0011` request (internal `case_11`) audit returned `INCOMPLETE` with four findings across search, analytics, support, and integration systems;
- Jira comment and issue-property receipts were written by the app;
- four remediation work items were created, retried, and reused idempotently without duplicates;
- restore-risk, complete, and not-applicable controls returned their expected verdicts;
- a Confluence receipt page was created in the configured Security Operations space with verdict, evidence, and hash details;
- the Ostryn Rovo agent read the stored audit, ran a fresh read-only audit, explained the evidence boundary, required confirmation for remediation, and reused existing work;
- the MCP audit tool was visible in Rovo Studio connected-app tools and added successfully to a draft custom validation agent.

## Challenges

The hardest product problem was scope honesty. A deletion audit can sound like absolute proof, but real assurance is always bounded by the connectors and evidence snapshots available at the audit time. The app therefore treats the evidence boundary and receipt integrity as first-class product surfaces instead of hiding them in documentation.

A second challenge was safe agency. It is easy to make an agent sound capable of deleting data; it is harder to design a useful assistant that can audit, explain, and create owned work while preserving human authority for consequential operations.

## Accomplishments

- A working end-to-end operational loop inside Jira: audit → evidence-backed verdict → receipt → remediation work → re-audit comparison.
- A deterministic audit contract with canonical audit, cited-evidence, and workspace-bundle fingerprints.
- Contrasting judge-runnable outcomes rather than a single scripted happy path.
- A Rovo/MCP surface with explicit evidence-boundary and confirmation behavior.
- A small authenticated remote service suitable for a constrained hackathon deployment.

## What we learned

The valuable unit is not an AI answer; it is an evidence-backed operational decision. Judges, privacy operators, and auditors need to know what was checked, what evidence was used, what remains outside scope, and what action happens next. Designing those trust boundaries into the workflow made the product stronger than simply exposing a powerful audit engine through a chat interface.

## What's next

Production directions include:

- tenant-configurable connectors for customer systems of record;
- live post-remediation evidence collection and verification;
- customer-managed evidence retention and deployment options;
- optional Teamwork Graph objects for deletion requests, evidence receipts, systems, owners, and remediation state;
- richer JSM intake and customer-visible privacy-status patterns; and
- policy packs for additional retention and regulatory workflows.

## Access and setup copy

Installation link: https://developer.atlassian.com/console/install/382b4bcf-f2cf-4b5b-ac59-3e127033086a?signature=AYABeH0d4J3meYYv%2FzSD4IgSPv8AAAADAAdhd3Mta21zAEthcm46YXdzOmttczp1cy13ZXN0LTI6NzA5NTg3ODM1MjQzOmtleS83MDVlZDY3MC1mNTdjLTQxYjUtOWY5Yi1lM2YyZGNjMTQ2ZTcAuAECAQB4CxqLTo9l4lqXuFjNim1xJM%2Bp%2F3TVP9xHS2BrU5DRRucBzyRZMDXjBWtrjavEJd8w%2FAAAAH4wfAYJKoZIhvcNAQcGoG8wbQIBADBoBgkqhkiG9w0BBwEwHgYJYIZIAWUDBAEuMBEEDBBBaIpm9r4I0aTEBQIBEIA7R5I2OKCzS6Z4YGhsjwRPgBNvLSmHidW0DMfYQFNbwqQmtYtfgC6bjBOAGL4ctzC5NU9X2ax%2FmX5zhMoAB2F3cy1rbXMAS2Fybjphd3M6a21zOmV1LXdlc3QtMTo3MDk1ODc4MzUyNDM6a2V5LzQ2MzBjZTZiLTAwYzMtNGRlMi04NzdiLTYyN2UyMDYwZTVjYwC4AQICAHi9bVMAkme4qVQX1fQHo6ePw3H40A7cGfz7yrmSfBWMXgH27JBoi863WBGDrL1467fWAAAAfjB8BgkqhkiG9w0BBwagbzBtAgEAMGgGCSqGSIb3DQEHATAeBglghkgBZQMEAS4wEQQMxnMiFDcqY%2BAxEolfAgEQgDvlC%2BNCbhu%2BZF86X8D9H2LwTSC9CnLtReQ6nEle8RYEchND6Th6%2BgFcPLpAIaMu7I0nmEvIuBLVfff8tAAHYXdzLWttcwBLYXJuOmF3czprbXM6dXMtZWFzdC0xOjcwOTU4NzgzNTI0MzprZXkvNmMxMjBiYTAtNGNkNS00OTg1LWI4MmUtNDBhMDQ5NTJjYzU3ALgBAgIAeDYASx0XCjkny4iLV6vz%2BKtEGSGT6kdt0QRpkn6D%2FlVEAel0eMV7tViWnULfMVwjsvkAAAB%2BMHwGCSqGSIb3DQEHBqBvMG0CAQAwaAYJKoZIhvcNAQcBMB4GCWCGSAFlAwQBLjARBAyeR65Dgn3g%2FA%2FbzO0CARCAO%2Bx8Zpfaw4NAMav7vCPRUPzubx%2B64b%2F3wF8qhzD4fVfSfJN3CDPLz%2BVDoH6ZWs%2FvcGhovhwT0gqfFLnAAgAAAAAMAAAQAAAAAAAAAAAAAAAAAOpMPSNeR9z6YfCJuXGgFDv%2F%2F%2F%2F%2FAAAAAQAAAAAAAAAAAAAAAQAAADKA19qxq9M3r2Xfik%2F8SCUQCUc1BbfsA%2BabCwWzk65WTR%2F%2F1O4b9wHi8eC8o2TaqWFVev9lilEIOqpIz4E8ymB4vHw%3D&product=jira&product=confluence

Judge setup guide: include the tested contents of `docs/codegeist-judge-setup.md` in the Devpost instructions field or link to a judge-visible copy.

Audit service health endpoint: `https://ostryn-codegeist.fly.dev/healthz` is operator-facing infrastructure evidence only; judges should use the installed Forge app, not call the service directly.

Demo video: https://youtu.be/7Fu1oz6XsWA

## Required explanation of technology requirement

Ostryn is a Forge app integrating Jira, Confluence optionally, Forge Remote, Rovo, and Atlassian MCP. The primary user experience is a native Jira issue panel. Forge functions invoke the remote evidence-audit service, store minimized audit state on the Jira issue, write Jira comments, create remediation issues and links, and optionally write a Confluence receipt. The app exposes a Rovo agent, a reusable Rovo skill, Rovo actions, and one `rovo:mcp` module so agents can invoke the same narrow audit workflow with explicit safety boundaries.
