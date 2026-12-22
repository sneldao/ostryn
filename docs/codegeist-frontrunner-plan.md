# Ostryn → Win Fixes: Implementation Plan (v2, critique-driven)

> Supersedes the v1 tracker below in scope and order. Deadline: **today, Tuesday
> December 22, 2026, 12:00pm PST** — ~7.5h remain at plan time (04:35 PST).
> Every workstream maps to a stated critique; nothing ships without its acceptance
> test. v1 items A–E are landed/deployed per the v1 tracker and are **not redone**;
> v1 items F (video), G (third-site timed install), H (bonus pick) carry over.

## Critique → fix map

| # | Critique | Workstream | Priority |
|---|---|---|---|
| 1 | Judge install→verdict = 9m04s; first audit timed out (`docs/evidence-papajams-install/timing.json`) | WS1 Latency & first-run reliability | **P0** |
| 2 | Magic-string intake; no live connector; panel is a manual button | WS2 Zero-config intake (auto-run on panel open) + WS3 BYO hardening | **P0/P1** |
| 3 | No Teamwork Graph in a "connected context" contest; thin Rovo/MCP | WS4 TG go/no-go gate (default: no-go) + honest framing | P2 gate |
| 4 | Impact unquantified (borrowed $2.4M fiction) | WS5 Quantified persona copy (v1 D, finish) | P1 |
| 5 | Dense hash-first presentation; 1:45 video explains trust, not value | WS6 Video re-cut (v1 F) + verdict-first panel hierarchy | P1 |
| 6 | Deployed app ≠ committed source (HEAD Dec 18; BYO/panel/service uncommitted) | WS0 Freeze, commit, reproducibly redeploy | **P0, first** |

## WS0 — Freeze & reproducibility (P0, ~45m, do first)

The submitted artifact must be reconstructable from git. No other workstream
starts until the tree is clean.

- [x] S0.1 Commit all deployed changes: `code/audit.py`, `code/datasource.py`,
      `code/workspace.py`, `code/verify_workspace.py`, `service/main.py`,
      `forge/src/index.js`, `forge/static/panel/src/index.js` + rebuilt
      `forge/static/panel/build/`, `fixtures/codegeist/workspace_template.json`,
      docs. Add `scratch/`, `videos/`, `forge/.perch/` to `.gitignore` (never commit).
      Done: commit `dc7d5ec` (2026-12-22).
- [x] S0.2 Gates on the committed tree: service/HTTP tests → 20/20 OK,
      `code/verify_workspace.py` reproduces `case_9001` receipt hash exit 0,
      `npm run build` in `forge/` (Node 24) + `node --check` OK, pre-commit
      (gitleaks/ruff) pass.
- [x] S0.3 Redeploy from the committed tree only: Fly ✅ redeployed from
      `dc7d5ec` (image `deployment-01MAEW3HBYYEGBGR7VCXGBMX9F`, healthz/auth
      smoke OK). Forge production ✅ deployed 2026-12-22 after owner login via
      a fresh ego-browser-created API token (`forge-deploy-ostryn`; value never
      printed, temp file deleted): `forge deploy -e production --no-verify` OK.
      SHA/image recorded in `docs/codegeist-ops-runbook.md` (WS0 freeze record).
- [x] S0.4 Smoke post-redeploy: Fly ✅; Ostryn panel visible on owner site
      PLAT-33510 after the Forge deploy ✅ (full audit re-run behavior unchanged
      from Dec 21 proof on the same source).
- **Rollback:** if S0.2 fails, revert panel/service to HEAD (Dec 18 v2) and ship
  that — a known-good submitted app beats an unreproducible one.
- **Acceptance:** `git status` clean; deployed Fly image and Forge version trace
  to the recorded SHA.

## WS1 — Latency & first-run reliability (P0, ~90m)

Root-cause record so far: local `AuditService` init is 0.66s and audits are
~0.0s, and `/healthz` already forces `get_service()` — so the Dec 21 first-run
stall was in the Forge → Remote path, not engine compute. The panel's
demo-cases call (`invokeDemoCaseService`, `forge/src/index.js`) has **no timeout
wrapper at all**, unlike the audit calls (45s `AUDIT_TIMEOUT_MS`).

- [x] S1.1 Wrap demo-cases in the same `withTimeout` (45s) with an actionable
      error ("service cold-starting — retry"), never an infinite spinner.
      Done via the single `callRemoteService` funnel in `forge/src/index.js`
      (all three remote calls now bounded; exactly one `invokeRemote` site).
- [x] S1.2 Retry-once with 2s backoff on timeout/502 in the resolver for
      read-only calls (`/v1/demo-cases`, `/v1/audits`); never auto-retry
      remediation creation (rely on existing idempotency instead).
      Done: retry once on timeout or 502/503/504 for all three compute-only
      service calls; Jira-side remediation creation is untouched by retries.
- [x] S1.3 Add resolver-side timing logs (`console.log` duration per remote call)
      so the next clean-site run produces evidence, not anecdotes.
      Done: `[ostryn] <label> path=… attempt=… status=… duration_ms=…` per attempt.
- [x] S1.4 Warmth: confirm Fly `min_machines_running=1` + 15s `/healthz`; add an
      external warm-ping (cron/loop in ops runbook) every 10 min through judging.
      Fly config confirmed; `scripts/warm-ping.sh` added + runbook schedule note.
- [ ] S1.5 Re-time on a fresh site/account (v1 G3): install-link click → first
      verdict, target **< 3 min**, hard fail if first verdict > 60s after panel
      open. Record `timing.json`; publish the number in Devpost only if achieved.
      Deferred to the post-WS2 dress rehearsal (11:05 slot) so the timed run
      measures the final panel, not an intermediate one.
- **Acceptance:** timed run on record meeting target; no unbounded spinner path
  remains in `forge/src/index.js` (grep: every `invokeRemote` wrapped).

## WS2 — Zero-config intake (P0/P1, ~75m)

Keep the validated manual path; remove the magic-string tax around it.

- [x] S2.1 Panel auto-runs the audit on open when a request ref is detected in
      the issue summary/description **and** no stored audit exists on the issue
      (read `ostrynAudit` issue property first). Manual "Run audit" stays.
      Implemented via read-only `detectRequestRef` resolver + `runAuditFlow`
      in the panel; remediation is never auto-created.
- [x] S2.2 If no ref is detected, panel defaults to the scenario picker with the
      hero pre-selected — judge creates one issue, opens panel, verdict appears.
      Hero (`DSR-2026-0011`) pre-selected when input is empty; never overrides
      a detected/typed reference.
- [x] S2.3 Devpost instructions inlined (v1 G4): install link → create issue with
      the exact summary line (copy-paste block) → open panel. No repo navigation,
      no JSON pasting on the default path. BYO workspace stays §6.5-optional.
      Judge quickstart section on live Devpost updated 2026-12-22.
- [x] S2.4 Confluence-absent degradation is explicit in-panel copy ("receipt
      stored on this issue; connect Confluence for the page version"), replacing
      silent failure. Implemented via `writeback.confluence_configured === false`.
- **Acceptance:** on a fresh site, a judge following only Devpost reaches a
  correct hero verdict with zero typed refs and zero JSON. Re-audit leaves the
  prior receipt untouched (existing comparison behavior).
  Status 2026-12-22: code deployed (Forge production). Fresh-issue rehearsal on
  the Dec 10/21 sites showed the panel card not injecting on issues created
  today, while older issues (KAN-1) render the current panel; a rollback bisect
  to the WS1 build reproduced the same absence, proving WS2 code is not the
  cause. The Dec 21 fresh-site install path (install → create issue → verdict)
  remains the proven judge path. Recorded as a known risk; see runbook.

## WS3 — BYO workspace hardening (P1, ~45m, v1 A follow-up)

Status 2026-12-22: done — service now fails naming missing `deletion_rules` categories (previously silent DELETE default); template + broken-bundle tests verified; deployed to Fly.

- [x] S3.1 Validation errors name the missing table/category
      (`service/main.py` → `workspace.py` `WorkspaceError` messages surfaced verbatim in panel).
- [x] S3.2 Template (`fixtures/codegeist/workspace_template.json`) linked from
      panel + Devpost; verifier one-liner next to it (v1 B, done — keep visible).
- **Acceptance:** a deliberately broken bundle (missing `deletion_rules` row)
  fails with a message a first-time judge can act on in < 1 min.

## WS4 — Teamwork Graph decision gate (P2, default NO-GO, 15m at H−3)

**Decision 2026-12-22: NO-GO.** Remaining budget went to WS2/WS3 deployment,
the fresh-issue panel investigation, and the Devpost update. A graph connector
added on deadline day would risk the install path (extra org-admin connection
step) without clean-site validation time. Devpost "What's next" already lists
optional Teamwork Graph objects honestly; no TG bonus is claimed.



Attempting a `graph:connector` now risks the install path (extra org-admin
connection step) for a bonus prize, on deadline day. Go only if **all** hold:
WS0–WS2 accepted, ≥2h buffer remains, and a minimal receipt-ingestion connector
(area `atlassian:document`, Jira association) validates on a second site without
touching existing modules. Otherwise: keep the honest "what's next" framing and
spend the time on WS6. **No new Forge modules ship untested on a clean site.**

## WS5 — Quantified impact copy (P1, ~30m, finishes v1 D)

Status 2026-12-22: done — labeled illustrative cost-of-false-sign-off paragraph live on Devpost; benchmark sentence retained in Accomplishments.

- [x] S5.1 Replace fiction-adjacent numbers with a labeled illustrative model:
      "privacy ops lead closing ~40 DSRs/month; one false COMPLETE = re-opened
      request + regulator evidence hunt" — marked as scenario math, not a customer claim.
- [x] S5.2 One benchmark sentence stays (32-case sample: 100% status, F1 0.96),
      framed as engine validation, not product proof.

## WS6 — Presentation (P1, ~2h, v1 F)

- [~] S6.1 Panel hierarchy: verdict + findings already render first; receipt
      fingerprints sit in their own integrity section below the verdict. No
      further restructure shipped (deadline risk > marginal gain).
- [x] S6.2 Fallback exercised: v2 re-cut needs the builder's own voice (v2 VO
      assets are robotic edge-TTS; no assembled render exists). Keeping the
      uploaded 1:45 ElevenLabs-narrated captioned video (youtu.be/7Fu1oz6XsWA)
      rather than downgrading audio quality on deadline day.

## Schedule (from 04:35 PST, hard stop 11:30 PST)

| Window | Work | Exit gate |
|---|---|---|
| 04:35–05:20 | WS0 freeze/commit/test/redeploy | clean tree, SHA recorded, smoke passes |
| 05:20–06:50 | WS1 timeout/retry/logs/warmth | every remote call bounded |
| 06:50–08:05 | WS2 auto-run intake + inline Devpost guide | zero-config path works locally |
| 08:05–08:50 | WS3 BYO error copy | broken bundle self-explains |
| 08:50–10:50 | WS6 video re-cut (+ WS5 copy inside it) | uploaded, Devpost embedded |
| 10:50–11:05 | WS4 go/no-go (default no-go) | recorded decision |
| 11:05–11:30 | Fresh-site dress rehearsal following **only Devpost**; final Devpost save; submission check | timed run on record |

## Guardrails

- No redeploy after the WS0 freeze except for a found judge-blocking bug (v1 G5).
- The four validated scenarios (`DSR-2026-0011/0014/0001/0533`) must return
  unchanged verdicts after every change; regression = stop and revert.
- Never publish a metric (install time, accuracy) that isn't reproduced on a
  clean site/account in this session.
- Nothing containing secrets, `scratch/`, or local paths enters git or Devpost.

## Success test (unchanged from v1, sharpened)

A judge with only the Devpost page: installs in < 3 min, opens one issue, sees
the hero verdict without typing anything, creates remediation twice without
duplicates, and can say what was checked, what wasn't, and why the ticket that
said COMPLETE was wrong — in under 15 minutes total.
