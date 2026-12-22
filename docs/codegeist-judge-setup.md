# Ostryn Codegeist judge setup

> Working setup guide. The audit service is deployed; replace bracketed Forge values after registration, production deployment, installation-link creation, and clean-site validation. Keep this file synchronized with what is actually tested.

## 1. What the judge needs

- A Jira Cloud site with permission to install Forge apps.
- Confluence on the same site is optional. The core Jira audit path works without it.
- Rovo availability is required only for the Rovo agent/MCP portion.
- No real personal data is needed. The demo workspace is fictional.

## 2. Install the app

1. Open the installation link: https://developer.atlassian.com/console/install/382b4bcf-f2cf-4b5b-ac59-3e127033086a?signature=AYABeH0d4J3meYYv%2FzSD4IgSPv8AAAADAAdhd3Mta21zAEthcm46YXdzOmttczp1cy13ZXN0LTI6NzA5NTg3ODM1MjQzOmtleS83MDVlZDY3MC1mNTdjLTQxYjUtOWY5Yi1lM2YyZGNjMTQ2ZTcAuAECAQB4CxqLTo9l4lqXuFjNim1xJM%2Bp%2F3TVP9xHS2BrU5DRRucBzyRZMDXjBWtrjavEJd8w%2FAAAAH4wfAYJKoZIhvcNAQcGoG8wbQIBADBoBgkqhkiG9w0BBwEwHgYJYIZIAWUDBAEuMBEEDBBBaIpm9r4I0aTEBQIBEIA7R5I2OKCzS6Z4YGhsjwRPgBNvLSmHidW0DMfYQFNbwqQmtYtfgC6bjBOAGL4ctzC5NU9X2ax%2FmX5zhMoAB2F3cy1rbXMAS2Fybjphd3M6a21zOmV1LXdlc3QtMTo3MDk1ODc4MzUyNDM6a2V5LzQ2MzBjZTZiLTAwYzMtNGRlMi04NzdiLTYyN2UyMDYwZTVjYwC4AQICAHi9bVMAkme4qVQX1fQHo6ePw3H40A7cGfz7yrmSfBWMXgH27JBoi863WBGDrL1467fWAAAAfjB8BgkqhkiG9w0BBwagbzBtAgEAMGgGCSqGSIb3DQEHATAeBglghkgBZQMEAS4wEQQMxnMiFDcqY%2BAxEolfAgEQgDvlC%2BNCbhu%2BZF86X8D9H2LwTSC9CnLtReQ6nEle8RYEchND6Th6%2BgFcPLpAIaMu7I0nmEvIuBLVfff8tAAHYXdzLWttcwBLYXJuOmF3czprbXM6dXMtZWFzdC0xOjcwOTU4NzgzNTI0MzprZXkvNmMxMjBiYTAtNGNkNS00OTg1LWI4MmUtNDBhMDQ5NTJjYzU3ALgBAgIAeDYASx0XCjkny4iLV6vz%2BKtEGSGT6kdt0QRpkn6D%2FlVEAel0eMV7tViWnULfMVwjsvkAAAB%2BMHwGCSqGSIb3DQEHBqBvMG0CAQAwaAYJKoZIhvcNAQcBMB4GCWCGSAFlAwQBLjARBAyeR65Dgn3g%2FA%2FbzO0CARCAO%2Bx8Zpfaw4NAMav7vCPRUPzubx%2B64b%2F3wF8qhzD4fVfSfJN3CDPLz%2BVDoH6ZWs%2FvcGhovhwT0gqfFLnAAgAAAAAMAAAQAAAAAAAAAAAAAAAAAOpMPSNeR9z6YfCJuXGgFDv%2F%2F%2F%2F%2FAAAAAQAAAAAAAAAAAAAAAQAAADKA19qxq9M3r2Xfik%2F8SCUQCUc1BbfsA%2BabCwWzk65WTR%2F%2F1O4b9wHi8eC8o2TaqWFVev9lilEIOqpIz4E8ymB4vHw%3D&product=jira&product=confluence
2. Select the judge Jira site.
3. Approve the requested Forge permissions.
4. If prompted for Confluence and the judge site has Confluence, connect it; otherwise skip the optional receipt page.

## 3. Create demo issues

Create four Jira issues in any project. Put the fictional deletion-request reference in the summary (or description) so the app detects it automatically — the panel also accepts a requester email and offers a curated scenario picker as a fallback:

| Issue summary | Request ref | Purpose |
|---|---|---|
| `Deletion request DSR-2026-0011 — workflow marked complete` | `DSR-2026-0011` | Hero incomplete audit: search, analytics, support, and synchronization evidence contradict the workflow claim. |
| `Deletion request DSR-2026-0014 — restore path check` | `DSR-2026-0014` | Restore-risk control: primary deletion appears complete, but a restore path can recreate data. |
| `Deletion request DSR-2026-0001 — completion control` | `DSR-2026-0001` | Complete control: evidence supports the deletion outcome. |
| `Deletion request DSR-2026-0533 — correction request` | `DSR-2026-0533` | Not-applicable control: the user did not authorize deletion. |

No additional fields are required. All people, tenants, and evidence in these demo requests are fictional.

## 4. Run the hero audit

1. Open the `DSR-2026-0011` issue.
2. In the **Ostryn deletion audit** issue panel, leave the input blank (the request ref is detected from the issue) or choose **Workflow says complete; four systems disagree**.
3. Select **Run audit**.
4. Expected result: `INCOMPLETE`.
5. Confirm the panel shows:
   - four findings across analytics, integration, search, and support systems;
   - an evidence receipt for `evidence_03`;
   - audit, cited-evidence, and workspace-bundle fingerprints;
   - an evidence-boundary limitation statement.
6. Confirm a Jira comment receipt is added or updated on the issue.

## 5. Create remediation work

1. In the same panel, select **Create remediation work**.
2. Expected result: ordered Jira work items are created for containment/deletion treatments.
3. Re-run the same action. Expected result: existing work is reused rather than duplicated.
4. Open one remediation item and confirm it includes acceptance criteria, the parent issue reference, the fictional-data warning, and the truncated audit fingerprint.

## 6. Run controls

Repeat the audit on the other seeded issues:

- `DSR-2026-0014` should be `INCOMPLETE` because of restore risk.
- `DSR-2026-0001` should be `COMPLETE` with verification evidence.
- `DSR-2026-0533` should be `NOT_APPLICABLE` with no deletion steps.

## 6.5 Closed-loop verification (recommended 2-minute proof)

1. After an `INCOMPLETE` audit, run **Create remediation work** if you want the
   owned Jira items (idempotent on re-run).
2. Fix the underlying source data (or apply the sandbox remediation below).
3. In the panel choose **Re-run and verify**. Ostryn re-collects evidence,
   re-audits, and shows PASS/FAIL per verification check with fresh evidence.
4. A PASS updates the stored receipt and audit history. The `jira:workflowValidator`
   blocks closing an `INCOMPLETE` issue until verification has passed; a
   non-Ostryn issue is never blocked.
5. If a step fails, the panel shows which check failed and which fresh evidence
   is missing; remediation remains open.

### Seedable sandbox tenant (local, one command)

```bash
python3 code/sandbox.py demo --db runs/sandbox_tenant.sqlite
```

The demo seeds INCOMPLETE, COMPLETE, NOT_APPLICABLE, and decoy cases; audits the
incomplete case; applies remediation with explicit confirmation; re-collects at
a later cutoff; and asserts the flip to `COMPLETE` with all verification checks
passing and a new receipt hash. This is the reproducible proof that changing
source data changes the verdict.

## 6.6 Bring your own evidence workspace (optional, 5 minutes)

The curated scenarios are one tour. To audit **your own** case:

1. Open the panel's **Bring your own evidence workspace** section. The fastest demo is to click **Load incomplete example**, run the audit, then click **Load remediated example** and run it again: the comparison should show `INCOMPLETE → COMPLETE` and verification `PASS` on fresh evidence.
2. Upload or paste a workspace bundle: JSON with six control tables (`deletion_requests`, `user_identities`, `user_audit_log`, `system_activity`, `deletion_rules`, `evidence_files`) plus text evidence files (`csv`, `json`, `log`, `sql`, `txt`). Limit 200 KB.
3. Start from the template at `fixtures/codegeist/workspace_template.json` in the submission repo (or the remediated companion `fixtures/codegeist/workspace_template_remediated.json`): it contains three worked cases (`case_9001` incomplete with an active data flow + leftover search record, `case_9002` complete, `case_9003` not-applicable).
4. Enter the request reference (e.g. `case_9001`) and run the audit. The verdict, ordered steps, evidence hashes, and system coverage matrix all come from your bundle.
5. Edit the bundle to fix the reported state and run the audit again: the panel compares the new receipt with the stored one and shows verification PASS/FAIL per check.
6. Verify it yourself: `python3 code/verify_workspace.py --bundle workspace.json --case case_9001 --receipt receipt.json` reproduces the audit hash without the remote service.

Customer-hosted evidence can also be collected through the HTTP/JSON connector
(`code/connectors/http_json.py`), which enforces a host allowlist, private-IP
SSRF rejection, no redirects, timeouts, and a response-size cap.

Authoring notes: evidence files are parsed for `resource_id` values (`account_N`, `search_N`, `data_flow_N`, …), identifiers seen with them link them to the request's subject, and `deletion_rules` must cover every data category your evidence contains. Reported workflow results are treated as claims, never proof.

## 6.7 Project page queue and fallback

Every Jira project gets an **Ostryn deletion audit queue** page (left nav →
Project pages). It lists all open `ostryn-remediation` work with status and
parent request, and provides a fallback audit form: enter an issue key (audit
+ receipt writeback) or a request reference (read-only audit). If an issue
panel ever fails to render, this page still reaches a verdict.

## 7. Optional Rovo/MCP path

If Rovo is enabled on the site:

1. Open the `DSR-2026-0011` issue.
2. Ask the Ostryn auditor: `Audit the deletion request on this issue`.
3. Expected behavior: the agent uses the read-only audit tool, reports the evidence-backed status and boundary, and does not claim production deletion authority.
4. Ask it to create remediation work. Expected behavior: it asks for explicit confirmation before invoking the consequential remediation action.
5. Ask it to verify remediation (`verify-remediation` action / MCP tool). Expected behavior: it re-audits and reports PASS/FAIL per verification check with fresh evidence IDs; closure is only claimed after PASS. The same tool is exposed through the `rovo:mcp` module for third-party MCP clients.

## 7.5 Teamwork Graph connector (module deployed; connection pending)

The `graph:connector` module is enabled in `forge/manifest.yml` (without
`orchestration.taskRunner`, which Atlassian's deploy validator rejects with
`No baseUrl provided in context`). Handlers live in `forge/src/index.js`
(`graphValidateConnection`, `graphConnectionChange`, `graphTaskRunner`,
`ingestAuditReceiptToGraph`, `searchTeamworkGraph`).

- To connect: an org admin connects **Ostryn deletion audit receipts** and
  optionally filters by Jira project keys.
- To publish a receipt from an issue: open the audit panel and choose
  **Publish receipt to Teamwork Graph**. Only a minimized receipt (verdict,
  fingerprints, systems, verification status) is published; no subject
  identifiers.
- If the connector is not connected, the panel shows a clear unavailable
  message and audits are unaffected.
- Live ingestion/search against a Teamwork-Graph-enabled org is still to be
  validated end to end.

## 8. Optional Confluence receipt

If Confluence is connected and `OSTRYN_CONFLUENCE_SPACE_ID` was configured by the app operator:

- a page titled `Ostryn deletion audit <ISSUE-KEY>` is created or updated;
- the page contains the verdict, receipt fingerprints, findings, and cited evidence hashes.

## 9. Operational configuration reference

These are operator/deployment details, not secrets to place in Devpost:

| Component | Variable | Purpose |
|---|---|---|
| Audit service | `OSTRYN_REQUIRE_AUTH=true` | Fail closed when the service token is missing. |
| Audit service | `OSTRYN_REQUIRE_FIT=true` | **Production setting.** Require a verified Atlassian Forge Invocation Token (JWKS signature, `forge/invocation-token` issuer, app audience, expiry); rejects static-token-only calls with 401. |
| Audit service | `OSTRYN_FORGE_APP_ID` | Optional comma-separated FIT audience override; defaults to the manifest app ID plus bare UUID. |
| Audit service | `OSTRYN_CODEGEIST_TOKEN` | Legacy shared token fallback, used only when FIT is not required. |
| Forge app | `OSTRYN_SERVICE_TOKEN` | Legacy header token (`x-ostryn-service-token`); not a substitute for Atlassian's FIT when `OSTRYN_REQUIRE_FIT=true`. |
| Forge app | `OSTRYN_SERVICE_BASE_URL` | Documented audit-service base URL (the manifest remote is currently hardcoded to `https://ostryn-codegeist.fly.dev`). |
| Forge app | `OSTRYN_CONFLUENCE_SPACE_ID` | Optional receipt-page space. |

## 9.5 Current deployed version

- Production runs app version `3.3.0` (Atlassian Administration shows `Version / Up to date 3.3.0`; Forge installation list shows `Version 3 / Up-to-date`). It includes the 3.0.0 project-page audit queue, Rovo/MCP `verify-remediation` action, Teamwork Graph read scopes, and the queue hotfix using Jira's current `POST /rest/api/3/search/jql` endpoint.
- All three installations are now `Version 3 / Up-to-date`: owner site `one-atlas-vkpd.atlassian.net` and the independent papa-account sites `papajams.atlassian.net` and `papasworkspace-25857694.atlassian.net`.
- Owner site project page at `/jira/software/projects/PLAT/apps/382b4bcf-f2cf-4b5b-ac59-3e127033086a/c1494c4f-3a05-4d66-a830-cfffa673a941` renders existing `ostryn-remediation` items `PLAT-33514`–`PLAT-33517`; **Hero: incomplete** returned `INCOMPLETE` with 4 findings / 4 remediation / 6 verification checks under strict FIT. Evidence: `docs/evidence-live-canary/2026-12-22-project-page-queue.txt`.
- Independent account canary on papa's `papajams` site project `KAN` (`/jira/software/projects/KAN/apps/382b4bcf-f2cf-4b5b-ac59-3e127033086a/c1494c4f-3a05-4d66-a830-cfffa673a941`): project page loaded under strict FIT, queue showed the empty state (`No remediation work yet…`), and **Hero: incomplete** returned `INCOMPLETE` with 4 findings / 4 remediation / 6 verification checks. Evidence: `docs/evidence-live-canary/2026-12-22-papajams-project-page.txt`.

## 10. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Panel says the remote service failed | Service URL or token mismatch | Check the deployed service `/healthz`, then verify both token variables. |
| 401 from audit service | Wrong/missing token, or FIT rejected | With production `OSTRYN_REQUIRE_FIT=true`, confirm the call comes through Forge Remote (Atlassian injects the FIT bearer) and that the app ID matches `OSTRYN_FORGE_APP_ID`/manifest app ID; otherwise for legacy mode set the same token in the service and Forge variables. |
| 503 from audit service | Strict auth enabled without server token | Configure `OSTRYN_CODEGEIST_TOKEN` on the service. |
| No demo scenarios render | `/v1/demo-cases` unreachable | Expand the panel's **System check** preflight; confirm the Forge Remote base URL and auth header. |
| Re-run and verify says stored audit came from a workspace | Workspace audits are not persisted as evidence | Update the workspace bundle and run the workspace audit again; the panel compares the new receipt automatically. |
| Workflow transition blocked | `INCOMPLETE` audit has no passing verification | Run **Re-run and verify** in the Ostryn panel and wait for PASS before closing. |
| Project page missing | Site still on an app version before 3.0.0 | Reinstall from the install link or run `forge install --upgrade` for the site. |
| Teamwork Graph context unavailable | Connector not connected or not yet enabled | Audits still work; enable the connector per §7.5 once validated with the org. |
| Confluence receipt absent | Optional integration not configured | Core audit is still valid; configure a space ID to enable the receipt. |
| Rovo cannot see tools | App connection/Rovo availability not ready | Reinstall/connect the app and confirm the site has Rovo enabled. |


## 10.1 Fly.io service deployment runbook

Operator-side deployment uses the repository-root `fly.toml` and remote builder; no local Docker installation is required. The expected sequence after Fly authentication is:

```bash
cd <repo-root>
fly auth login
fly apps create ostryn-codegeist --org personal --yes
fly secrets set OSTRYN_CODEGEIST_TOKEN=<strong-random-token> -a ostryn-codegeist
fly deploy . -a ostryn-codegeist --remote-only --ha=false --now
curl https://ostryn-codegeist.fly.dev/healthz
```

If the `ostryn-codegeist` app name is unavailable, choose a unique suffix, update `app` in `fly.toml`, and use the resulting `https://<app>.fly.dev` host everywhere else. Do not put the service token in `fly.toml`, git, Devpost, or the public video.


## 10.2 Forge production deployment runbook

The Forge CLI requires an Atlassian API token; there is no browser-only login path in CLI 16.0.0. Do not paste the token into chat, git, Devpost, screenshots, or the demo video.

Operator sequence:

```bash
cd <repo-root>/forge
export PATH="$HOME/.nvm/versions/node/v24.22.2/bin:$PATH"
./node_modules/.bin/forge login
./node_modules/.bin/forge register
./node_modules/.bin/forge deploy -e production
printf '%s' "<service-token>" | ./node_modules/.bin/forge variables set OSTRYN_SERVICE_TOKEN --encrypt --read-secret-value -e production
./node_modules/.bin/forge install -e production
```

Use Node 24, not Node 26. The app id is already registered in `forge/manifest.yml` (`382b4bcf-f2cf-4b5b-ac59-3e127033086a`); `forge register` is only for a fresh app. The audit-service URL is intentionally hardcoded in the manifest remote to avoid manifest-variable substitution regressions. Set `OSTRYN_CONFLUENCE_SPACE_ID` only after choosing the receipt space.

Known CLI/schema mismatch: `@forge/cli` 16.2.0's bundled `@forge/manifest` schema still rejects the documented `app.rovo` metadata block (`AppSchema` has `additionalProperties: false` and no `rovo` property). Deploy with `--no-verify` for that reason only; server-side manifest validation accepted the block on the production deploy (verified Dec 18, 2026). If the server ever rejects it, temporarily remove only `app.rovo` while keeping `rovo:agent`, `rovo:skill`, and `rovo:mcp`. CLI login on 16.2.0 is token-based: `npx forge login -u <owner-email> --read-token --non-interactive < token-file`.

After production deployment, create the judge link in the Atlassian Developer Console under **Distribution → Sharing**. `forge install` installs the app on the operator site but does not create the public judge installation link.

## 11. Current validation facts

The Forge app ID is `382b4bcf-f2cf-4b5b-ac59-3e127033086a`; distribution console: `https://developer.atlassian.com/console/myapps/382b4bcf-f2cf-4b5b-ac59-3e127033086a/manage/distribution`.

- Public installation link: https://developer.atlassian.com/console/install/382b4bcf-f2cf-4b5b-ac59-3e127033086a?signature=AYABeH0d4J3meYYv%2FzSD4IgSPv8AAAADAAdhd3Mta21zAEthcm46YXdzOmttczp1cy13ZXN0LTI6NzA5NTg3ODM1MjQzOmtleS83MDVlZDY3MC1mNTdjLTQxYjUtOWY5Yi1lM2YyZGNjMTQ2ZTcAuAECAQB4CxqLTo9l4lqXuFjNim1xJM%2Bp%2F3TVP9xHS2BrU5DRRucBzyRZMDXjBWtrjavEJd8w%2FAAAAH4wfAYJKoZIhvcNAQcGoG8wbQIBADBoBgkqhkiG9w0BBwEwHgYJYIZIAWUDBAEuMBEEDBBBaIpm9r4I0aTEBQIBEIA7R5I2OKCzS6Z4YGhsjwRPgBNvLSmHidW0DMfYQFNbwqQmtYtfgC6bjBOAGL4ctzC5NU9X2ax%2FmX5zhMoAB2F3cy1rbXMAS2Fybjphd3M6a21zOmV1LXdlc3QtMTo3MDk1ODc4MzUyNDM6a2V5LzQ2MzBjZTZiLTAwYzMtNGRlMi04NzdiLTYyN2UyMDYwZTVjYwC4AQICAHi9bVMAkme4qVQX1fQHo6ePw3H40A7cGfz7yrmSfBWMXgH27JBoi863WBGDrL1467fWAAAAfjB8BgkqhkiG9w0BBwagbzBtAgEAMGgGCSqGSIb3DQEHATAeBglghkgBZQMEAS4wEQQMxnMiFDcqY%2BAxEolfAgEQgDvlC%2BNCbhu%2BZF86X8D9H2LwTSC9CnLtReQ6nEle8RYEchND6Th6%2BgFcPLpAIaMu7I0nmEvIuBLVfff8tAAHYXdzLWttcwBLYXJuOmF3czprbXM6dXMtZWFzdC0xOjcwOTU4NzgzNTI0MzprZXkvNmMxMjBiYTAtNGNkNS00OTg1LWI4MmUtNDBhMDQ5NTJjYzU3ALgBAgIAeDYASx0XCjkny4iLV6vz%2BKtEGSGT6kdt0QRpkn6D%2FlVEAel0eMV7tViWnULfMVwjsvkAAAB%2BMHwGCSqGSIb3DQEHBqBvMG0CAQAwaAYJKoZIhvcNAQcBMB4GCWCGSAFlAwQBLjARBAyeR65Dgn3g%2FA%2FbzO0CARCAO%2Bx8Zpfaw4NAMav7vCPRUPzubx%2B64b%2F3wF8qhzD4fVfSfJN3CDPLz%2BVDoH6ZWs%2FvcGhovhwT0gqfFLnAAgAAAAAMAAAQAAAAAAAAAAAAAAAAAOpMPSNeR9z6YfCJuXGgFDv%2F%2F%2F%2F%2FAAAAAQAAAAAAAAAAAAAAAQAAADKA19qxq9M3r2Xfik%2F8SCUQCUc1BbfsA%2BabCwWzk65WTR%2F%2F1O4b9wHi8eC8o2TaqWFVev9lilEIOqpIz4E8ymB4vHw%3D&product=jira&product=confluence
- Audit service: `https://ostryn-codegeist.fly.dev` (Fly image from commit `8143c98`; `/healthz` reports `fit_required:true`)
- Production deploy + strict FIT validation (Dec 22, 2026): unauthenticated `/v1/preflight` and `/v1/workspace/examples/incomplete` return 401. Live owner-site panel preflight and the built-in workspace closure demo (`Load incomplete example` → `INCOMPLETE`; `Load remediated example` → `COMPLETE`, verification `PASS` 3/3, changed receipt fingerprint) passed under strict FIT; the independent `papajams` site panel also passed preflight with the new example buttons. Evidence: `docs/evidence-live-canary/`.
- Internal validation site: `one-atlas-vkpd.atlassian.net` (Jira and Confluence installed)
- Internal validation project: `PLAT` / Platform Development
- Confluence receipt space validated: `SECOPS`, space ID `1867776`
- Confluence receipt page validated: `Ostryn deletion audit PLAT-33510`, page ID `4194305`

Validated on December 10, 2026 (owner site; operator-facing refs are the DSR ids — internal `case_NNN` ids in parentheses are legacy and still accepted):

| Check | Result |
|---|---|
| `PLAT-33510` / `DSR-2026-0011` (`case_11`) | `INCOMPLETE`, 4 findings, 4 remediation steps, 6 verification checks, evidence `evidence_03`, audit hash prefix `4022e4f7c7092889` |
| Jira writeback | receipt comment `84900` created/updated by the `ostryn` app; issue property `ostrynAudit` stored with `commented=true` and `property_updated=true` |
| Remediation creation | `PLAT-33514` through `PLAT-33517` created with acceptance criteria, parent reference, fictional-data warning, labels, and truncated audit fingerprint |
| Remediation idempotency | repeated panel action and Rovo action reused the same four items; no duplicates |
| `PLAT-33511` / `DSR-2026-0014` (`case_14`) | `INCOMPLETE`, restore risk in `backup_service` |
| `PLAT-33512` / `DSR-2026-0001` (`case_01`) | `COMPLETE`, evidence `evidence_54` |
| `PLAT-33513` / `DSR-2026-0533` (`case_533`) | `NOT_APPLICABLE` |
| Confluence receipt | page created in `SECOPS`; content includes `INCOMPLETE`, `evidence_03`, audit/evidence hashes, and fictional-data warning |
| Rovo agent | discoverable as `Ostryn auditor`; read stored audit, ran fresh read-only audit, explained evidence boundary, and used platform confirmation before remediation |
| Rovo MCP | `Audit deletion request` was visible in Rovo Studio connected-app tools and successfully added to a draft custom validation agent |

## 12. Independent (second-account) installation proof — December 18, 2026

The public installation link was installed from a **separate Atlassian account that is not the app owner**, on a fresh site that had no prior relationship with the app:

- Account: `papaandthejimjams@gmail.com` (orgs `papajams`, `papasworkspace-25857694`)
- Site: `papasworkspace-25857694.atlassian.net` (Jira Free + Confluence Free added on the day of the test)
- Result: install succeeded via the public link; Admin console → Connected apps shows `ostryn` with **2 connections (Jira required + Confluence)**, "Installed on Dec 18, 2026", "Method: Manual", version **2.2.0, up to date**
- Evidence screenshots: `docs/evidence-independent-install/` (`02-install-success.png`, `04-connected-apps.png`)
- A demo issue `KAN-1` ("Deletion request DSR-2026-0011 — workflow marked complete") was created on that site to exercise the panel.
- On December 18, 2026 the app was redeployed to production (version 2) with the DSR request-ref intake and re-verified on the owner site: `PLAT-33510` panel run with `DSR-2026-0011` returned `INCOMPLETE` (4 findings / 4 remediation / 6 verification), wrote the Jira receipt comment, updated Confluence receipt page `4194305`, and showed a stable re-audit comparison. Installed sites (including the independent test site) auto-update to the latest deployed version.


## 12.1 Timed clean-site replacement — December 21, 2026

After the accidental `one-atlas-z5t5j` installation was removed, the clean-site timed run was repeated on `papajams.atlassian.net`, a wholly-papa org/site with no fondof installation or ownership overlap:

- Account: `papaandthejimjams@gmail.com`; installer shown in admin as `papaandthejimjams`.
- Site: `papajams.atlassian.net` (Jira only; Confluence was not added).
- Admin result: `ostryn`, Method `Manual`, installed Dec 21, 2026, version `2.4.0`, `Up to date`, one Jira connection.
- Install-link click (`18:31:00.049Z`) to first panel verdict (`18:40:04.812Z`): **544.8 seconds = 9 minutes 4.8 seconds**. The installation dialog itself completed 65.1 seconds after the install-link click; confirm-to-success was 34.3 seconds.
- Broader provisioning-inclusive timer, from first Kanban-space creation on the newly provisioned site through the same verdict, was 600.7 seconds. That broader number includes space creation, browser account switching, and first-time operator/automation familiarization; the judge-path number above is the end-card measurement because judges start with an existing Jira site/project.
- First verdict on `KAN-1` / `DSR-2026-0011`: `INCOMPLETE`, 4 findings, 4 remediation steps, 6 verification checks, audit hash prefix `f0950d6383b6d80b3e73cb7c`. Jira receipt writeback succeeded. Confluence receipt writeback failed as expected because the site has no Confluence product.
- Evidence: `docs/evidence-papajams-install/` (`timing.json`, `install-success.png`, `first-verdict-accessibility-snapshot.txt`, `connected-apps.txt`, `connected-app-detail.txt`).

Remaining honest caveats after submission:

- privacy and terms pages are publicly reachable in this repository;
- the public captioned demo video is available at https://youtu.be/7Fu1oz6XsWA (older 2.x walkthrough; the fresh 3.3.0 upload is being swapped in before final submission);
- the demo evidence workspace is repository-packaged synthetic data (fictional), not a live tenant connector — this limitation is stated on the app's evidence boundary.
