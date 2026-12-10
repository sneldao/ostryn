# Ostryn Codegeist 2026 competitive analysis

> Working strategy document. Last updated: 2026-12-09.
> Companion private loss analysis: `docs/codegeist-premortem.md` (gitignored).

## 1. Judging reality

Codegeist 2026 is judged equally on five criteria:

1. **Technological Implementation** — real Forge usage, non-trivial implementation, works when installed through the judge link.
2. **Design** — complete coherent product experience, not a proof of concept.
3. **Potential Impact** — credible specific problem for a real audience, demonstrated by the app.
4. **Innovation/Idea** — meaningfully different from existing concepts.
5. **Presentation** — video and pitch make the end-to-end workflow easy to understand.

Important implications:

- Stage one is effectively pass/fail. Without a working installation link, nothing else matters.
- Technological Implementation is the tie-breaker.
- Judges evaluating Rovo entries are expected to have Rovo, Teamwork Graph API, and Forge LLMs available, but setup requirements still need to be stated.
- The first three minutes of the video carry disproportionate weight because judges are not required to watch beyond five minutes and may not watch the full video.

## 2. What recent winners had in common

Public writeups for Codegeist 2024/2025 show a consistent pattern. Winning apps are not merely technically clever; they are complete operational loops embedded in Atlassian products.

### Frank — 2025 Business Teams winner, Best Rovo winner

- Connects Jira, Confluence, and Rovo into one permission-aware people-management experience.
- Does not ask users to leave their existing work surface.
- Uses native objects, permissions, workflows, documentation, and Rovo answers.
- Lesson for Ostryn: the panel must feel like part of the privacy operator's Jira workflow, not a demo iframe. Permission/data-minimization language matters.

### FleetOps — 2025 Specialized Industries winner, Best Rovo winner

- Shows a concrete before/after operational incident loop.
- Intake is messy; the app structures it, identifies the asset, asks for missing information, and gives recommendations.
- Lesson for Ostryn: start with a deletion ticket that looks complete, contradict it with evidence, create owned work, and verify the path forward. Do not lead with architecture.

### Secure Notes for Jira — 2025 Software Teams winner

- Sharp security boundary: zero-trust, burn-after-reading, protected by platform design.
- Short legible demo.
- Lesson for Ostryn: trust architecture is part of the product. A privacy product cannot hand-wave remote egress, tokens, retention, or data minimization.

### Compliant Workflows for Jira — 2025 third place

- Audits existing configuration, explains concrete risks, applies fixes, and generates reports.
- Lesson for Ostryn: compliance products win when they produce actionable operational work, not just observations.

### Immutable Ledger for Jira — 2025 Best Runs on Atlassian winner

- Makes audit records tamper-evident with SHA-256 hash chaining.
- Explicitly positions verification against mutable native history.
- Lesson for Ostryn: evidence receipts need canonical fingerprints and boundary language. Do not copy the ledger product; make integrity a property of the deletion audit.

### Runbook Rabbit — 2024 High-Velocity Service Management winner

- Puts relevant operational knowledge directly in front of a Jira agent.
- Human remains in control.
- Lesson for Ostryn: Rovo should orchestrate a careful audit workflow and ask before consequential actions, not merely expose raw API tools.

## 3. Marketplace competitive frame

Ostryn should not position itself as another PII scanner. That market is crowded and the comparison is unfavorable if the demo does not scan live Atlassian content.

Adjacent products include:

- **Velum Privacy** — scans Jira and Confluence, masks/redacts/erases PII, exports audit-ready evidence, and emphasizes Forge-native/no-vendor-server operation.
- **Data Protection Toolkit** — scans/redacts/anonymizes Jira data, supports DSAR and right-to-be-forgotten workflows.
- **PII Guard / PII Shield / LeakRadar / Soteri** — detect PII/secrets in Atlassian content, redact or triage, and produce audit evidence.
- **GDPR/user anonymizer tools** — focus on cleaning Atlassian user/account traces.

Ostryn's different wedge:

> Ostryn is **deletion assurance across systems of record and recreation paths**, not a scanner for PII inside Jira or Confluence.

The unique questions are:

1. Did deletion actually happen in the systems of record?
2. Can an active sync, export, search index, backup, or restore path recreate the data?
3. What remediation is required, in what order, and what verification must pass before closure?

That distinction must be visible in the first minute of the demo. If the panel looks like a PII findings list, judges will bucket Ostryn with existing Marketplace tools.

## 4. Strategic implications for Ostryn

### Must be visible in the product

- Evidence boundary: which systems and evidence snapshots were checked, at what cutoff, and what remains outside scope.
- Recreation risk: sync/restore paths are first-class findings, not just leftover records.
- Receipt integrity: canonical audit fingerprint, evidence file hashes, evidence bundle fingerprint, deterministic engine version.
- Safe action boundary: Ostryn creates remediation work and verification guidance; it does not delete production records.
- Contrasting outcomes: `INCOMPLETE`, `COMPLETE`, and `NOT_APPLICABLE` must all be easy to run.

### Must be visible in the writeup

- Exact Forge modules used: Jira issue panel, Forge Remote, Rovo agent, reusable Rovo skill/actions, MCP tools.
- Why the engine is non-trivial: identity resolution, temporal evidence reconstruction, policy treatment, recreation-risk detection, ordered remediation and verification.
- Existing evaluation evidence from the original deterministic benchmark, framed as engine validation rather than the product demo.
- Security/privacy posture: what leaves Atlassian, what is stored, what is minimized, what is fictional in the demo.

### Must be avoided

- Calling the result absolute proof. Use “evidence supports” within a defined boundary.
- Leading with fixture IDs or HackerRank batch evaluation.
- Claiming production connectors that do not exist.
- Adding Teamwork Graph at the expense of a working install, audit loop, and video.

## 5. Bonus-prize strategy

Highest-value credible bonuses:

1. **Best app with Atlassian MCP** — already aligned because the app exposes narrow audit/remediation tools through `rovo:mcp`.
2. **Best Agents** — now strategically aligned through a `rovo:agent`, reusable `rovo:skill`, and read/write action separation with explicit confirmation boundaries.

Teamwork Graph is attractive but dangerous. A minimal receipt/object ingestion path could be compelling, but only after deployment and the core Jira workflow are proven. Marketplace publication is unlikely to be the best use of the remaining hackathon window unless the app is otherwise stable early.

## 6. Bar for a frontrunner submission

Ostryn is frontrunner-grade only if a judge can say all of the following after a clean install:

- “The app installed and worked without me debugging it.”
- “I saw a deletion ticket marked complete get contradicted by evidence across several systems.”
- “The evidence boundary and receipt fingerprint made the result feel auditable rather than generated.”
- “The app created useful remediation work without claiming dangerous deletion authority.”
- “Rovo/MCP was useful because it encoded the audit workflow and safe-action boundaries.”
- “This is clearly different from a PII scanner or audit-log viewer.”
- “The demo video showed the complete loop in the first three minutes.”

## 7. Source notes

Primary public references consulted on 2026-12-09:

- Codegeist 2026 overview, rules, resources, judging criteria, installation-link guidance, and bonus-prize announcements on Devpost.
- Atlassian Codegeist 2024/2025 winner announcements.
- Public Devpost writeups for Frank, FleetOps, Secure Notes for Jira, Compliant Workflows for Jira, Immutable Ledger for Jira, Runbook Rabbit, and related projects.
- Atlassian Marketplace listings for Velum Privacy, Data Protection Toolkit, PII Guard, PII Shield, LeakRadar, and Soteri.
- Atlassian Forge documentation for Rovo agent/action/skill/MCP modules and Teamwork Graph connectors.
