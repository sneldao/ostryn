# Ostryn Codegeist demo video script

> Target: under 5 minutes; complete operational loop visible in the first 3 minutes. This is a production script, not a feature wishlist. Cut any section that is not working on the clean judge site.

## Narrative rule

Do not open with architecture. Open with the operational contradiction:

> The deletion workflow says complete. The evidence says the person is still there.

## 0:00–0:20 — problem and stakes

Visual: Jira issue titled `Deletion request DSR-2026-0011 — workflow marked complete`. (The recorded video used the legacy `case_11` id in the issue title; both forms are detected by the app.)

Script:

> Privacy teams close deletion requests in Jira, but the workflow status is only a claim. Data can survive in analytics, support systems, search indexes, exports, backups, and synchronization paths. Ostryn audits what actually happened and turns the result into owned remediation work.

## 0:20–1:25 — hero audit in Jira

Actions:

1. Open the hero issue.
2. Show the Ostryn panel.
3. Select the curated hero scenario or leave the input blank.
4. Run the audit.
5. Pause on the `INCOMPLETE` verdict.
6. Scroll through the four systems, evidence receipt, and integrity section.

Script:

> This ticket says the deletion is complete. Ostryn evaluates the evidence instead of trusting that claim. Here the evidence contradicts the workflow in four places: analytics identifiers remain exposed, support material still contains the subject, a search record remains, and an active integration path can recreate the data.
>
> The panel also shows the evidence boundary. Ostryn is not claiming universal proof; it is making a scoped, evidence-backed assessment. The audit fingerprint, cited-evidence fingerprint, and workspace-bundle fingerprint make the receipt tamper-evident.

## 1:25–2:10 — writeback and remediation

Actions:

1. Show the Jira comment receipt.
2. Click **Create remediation work**.
3. Open one remediation item.
4. Re-click or mention idempotency.

Script:

> Ostryn writes the receipt back to the operational issue, then creates ordered remediation work without taking production-delete authority. Each item tells the system owner what treatment is required and what verification must happen afterward. Retrying the action resumes the existing plan instead of duplicating work.

## 2:10–2:45 — Rovo/MCP surface

Actions:

1. Ask the Ostryn auditor in Rovo: `Audit the deletion request on this issue`.
2. Show the answer and evidence-boundary language.
3. Ask for remediation and show the confirmation boundary.

Script:

> The same audit is available to agents through a narrow MCP surface. Read-only audit actions are separated from consequential remediation actions, and the agent is instructed to ask before creating work. This makes the agent useful without giving it deletion authority.

## 2:45–3:20 — controls

Actions:

1. Run or show `DSR-2026-0014` restore-risk control.
2. Run or show `DSR-2026-0001` complete control.
3. Run or show `DSR-2026-0533` not-applicable control.

Script:

> The demo is not a single happy path. A second case shows backup restore risk even when the primary record is gone. A control case shows evidence-supported completion. A correction request is correctly not applicable.

At this point the core story is complete. If time is short, end here with the closing statement.

## 3:20–4:10 — technical depth and differentiation

Visual: brief architecture diagram or fixture/evidence file plus test results. Do not dwell on code.

Script:

> Under the panel is a deterministic evidence engine. It resolves current and historical identifiers, reconstructs record state at the audit timestamp, applies retention and tombstone policy, detects active recreation paths, and orders containment before dependent deletion. The original benchmark evaluation reached 100 percent status accuracy on the labelled sample set with strong step and evidence metrics.
>
> This is different from a PII scanner. Ostryn is not asking whether sensitive text exists in Jira. It is asking whether a deletion request actually succeeded across systems of record and whether sync or restore paths can undo it.

## 4:10–4:45 — trust posture and roadmap

Script:

> The hackathon demo uses only fictional data and minimizes what leaves Atlassian. The service uses authenticated remote access, strict-production mode, minimized receipts, and fictional evidence. A production version would add tenant-specific connector configuration, customer-managed retention, live post-remediation verification, and optional graph-backed organizational memory.

## 4:45–5:00 — close

Script:

> Ostryn turns deletion closure from a workflow claim into evidence-backed assurance: findings, owned remediation, verification criteria, and a tamper-evident receipt inside the tools where privacy operations already happen.

## Validated recording environment

Use the validated demo site `one-atlas-vkpd.atlassian.net` and project `PLAT`:

- hero: `PLAT-33510` / request ref `DSR-2026-0011` (internal `case_11`) / expected `INCOMPLETE`;
- restore-risk control: `PLAT-33511` / `DSR-2026-0014`;
- complete control: `PLAT-33512` / `DSR-2026-0001`;
- not-applicable control: `PLAT-33513` / `DSR-2026-0533`;
- remediation items already created: `PLAT-33514` through `PLAT-33517`;
- Confluence receipt: `Ostryn deletion audit PLAT-33510` in `SECOPS`.

The Rovo flow has been validated exactly as scripted: select the `Ostryn auditor`, ask it to audit the issue, optionally ask for a fresh read-only audit, then ask for remediation and show the platform confirmation plus idempotent reuse.

## Recording checklist

- [ ] Clean browser profile; no personal bookmarks, tokens, email, or real tenant data.
- [ ] Use the validated demo site or a clean judge-like site; hide anything unrelated or personal.
- [ ] Show the actual panel and writeback; no slides substituted for product behavior.
- [ ] The first three minutes contain problem, live audit, evidence, receipt, and remediation.
- [ ] Do not say “prove deletion” without the evidence-boundary qualifier.
- [ ] Do not expose direct synthetic personal identifiers in close-up frames.
- [ ] Record at 1080p or better; use zoomed browser text.
- [x] Previously published public YouTube video is under five minutes: https://youtu.be/7Fu1oz6XsWA (1:45, captions; older 2.x walkthrough).
- [ ] Fresh 3.3.0 walkthrough (2:48, captions) uploaded to YouTube as public and linked from Devpost; local render in the development repo at `videos/codegeist-demo/renders/ostryn-codegeist-demo-3.3.0.mp4`.
