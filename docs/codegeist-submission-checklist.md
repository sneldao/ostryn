# Ostryn Codegeist submission checklist

> Last updated: December 22, 2026 (Forge app 3.3.0 + graph connector module, project-page queue, strict FIT closure canary, clean product repo, fresh 3.3.0 video recorded).

**Submitted on Devpost and ready for final save after the new video link is swapped in.** The production Forge app is `3.3.0` on all three installed sites, the strict-FIT Fly service is healthy, the clean product repo is published, and the code on `main` includes the full WS1/WS2/WS3/WS4/WS8 slice. Independent second-account install and project-page canaries completed (see `docs/codegeist-judge-setup.md` §12 and `docs/evidence-live-canary/`). Edits remain possible until Dec 22, 2026 12:00 PT.

## Final owner actions (remaining)

1. **Video swap:** upload the fresh 3.3.0 walkthrough (2:48, captions sidecar; local render in the development repo at `videos/codegeist-demo/renders/ostryn-codegeist-demo-3.3.0.mp4`, also copied to `~/Downloads`) to YouTube as public, then update the Devpost video field and the old `https://youtu.be/7Fu1oz6XsWA` link in `README.md`, `docs/codegeist-devpost-draft.md`, `docs/codegeist-ops-runbook.md`, `docs/codegeist-demo-script.md`, `docs/codegeist-judge-setup.md`, and the published product repo.
2. **Final Devpost pass:** verify the live page, install link, public product repo, and video embed, then save/submit before 12:00 PT.
3. **Optional publish:** push merged `main` to `personal`; rebuild the clean product repo with `scripts/build_product_repo.sh` and push it if docs changed after sign-off.

## Hard gates

| Gate | Status | Evidence / remaining action |
|---|---|---|
| Runnable deterministic audit engine | Done | 54 Python tests pass in the clean product repo (1 regression-only test skips there), 9 Node tests pass, 518-case offline regression produces zero diffs; re-run Dec 22. |
| Public audit service | Done | `https://ostryn-codegeist.fly.dev`; `/healthz` 200 with `cases_loaded: 550`, `fit_required: true`; unauthenticated `/v1/audits` returns 401 (rechecked Dec 22). |
| Forge production deployment | Done | App ID `382b4bcf-f2cf-4b5b-ac59-3e127033086a`, app `3.3.0` (`Version 3 / Up-to-date`); includes project-page queue search hotfix (`POST /rest/api/3/search/jql`), Rovo/MCP `verify-remediation`, workflow verification gate, built-in workspace examples, and enabled `graph:connector` module. |
| Production service token | Done | `OSTRYN_SERVICE_TOKEN` encrypted/masked in Forge; production enforces strict FIT (`OSTRYN_REQUIRE_FIT=true`). |
| Installed on validation site | Done | All three sites are `Version 3 / Up-to-date`: owner `one-atlas-vkpd.atlassian.net` and independent papa-account sites `papajams.atlassian.net` and `papasworkspace-25857694.atlassian.net`. |
| Demo issues exist | Done | `PLAT-33510` through `PLAT-33513`; independent `KAN-1` and queue canary on `KAN`. |
| Hero panel audit | Done | `DSR-2026-0011` (internal `case_11`) returned `INCOMPLETE` through the real panel; re-verified under 3.3.0 and strict FIT on owner and independent sites. |
| Jira comment/property writeback | Done | Comment `84900`; issue property `ostrynAudit` present. |
| Remediation creation | Done | `PLAT-33514` through `PLAT-33517`. |
| Remediation idempotency | Done | repeated panel/Rovo attempts created no duplicates. |
| Closed-loop workspace proof | Done | Live owner + independent-site `INCOMPLETE -> COMPLETE` built-in workspace example flip, verification `PASS` 3/3, receipt fingerprint changed under strict FIT (`docs/evidence-live-canary/`). |
| Project-page queue | Done | Owner `PLAT` page lists `PLAT-33514`–`PLAT-33517`; independent `papajams` `KAN` page renders empty state (`No remediation work yet…`); both quick audits return `INCOMPLETE` (4 findings / 4 remediation / 6 verification). |
| Teamwork Graph connector | Module deployed; live connection pending | `graph:connector` enabled in `forge/manifest.yml`; panel publish action degrades cleanly; org-admin connection and live ingestion/search validation still pending. |
| Workflow verification gate | Implemented; unit-tested | `jira:workflowValidator` decision extracted to `lib.js`; 9 Node tests total; not yet attached to a live Jira transition. |
| Clean public product repo | Done | https://github.com/udirobert/ostryn-product; fresh-clone tests pass (54 passed, 1 skipped); includes current connectors, 3.3.0 graph module, metrics, cold-read/pilot docs. |
| Cold read + pilot baseline | Done with honest scope | 4/4 independent synthetic readers stated the deletion-assurance wedge correctly; internal simulated baseline in `docs/pilot-protocol.md`; human cold read and real operator pilot still pending. |
| Control cases | Done | `DSR-2026-0014` restore risk, `DSR-2026-0001` complete, `DSR-2026-0533` not applicable (internal `case_14`/`case_01`/`case_533`). |
| Confluence receipt | Done | `SECOPS` space ID `1867776`; page `4194305` contains verdict/hash/evidence details. |
| Rovo agent behavior | Done | stored audit, fresh read-only audit, evidence-boundary explanation, platform-confirmed remediation reuse. |
| Rovo MCP exposure | Done | `Audit deletion request` visible in Rovo Studio connected-app tools and added to a draft validation agent. |
| Sharing/installation link created | Done | https://developer.atlassian.com/console/install/382b4bcf-f2cf-4b5b-ac59-3e127033086a?signature=AYABeH0d4J3meYYv%2FzSD4IgSPv8AAAADAAdhd3Mta21zAEthcm46YXdzOmttczp1cy13ZXN0LTI6NzA5NTg3ODM1MjQzOmtleS83MDVlZDY3MC1mNTdjLTQxYjUtOWY5Yi1lM2YyZGNjMTQ2ZTcAuAECAQB4CxqLTo9l4lqXuFjNim1xJM%2Bp%2F3TVP9xHS2BrU5DRRucBzyRZMDXjBWtrjavEJd8w%2FAAAAH4wfAYJKoZIhvcNAQcGoG8wbQIBADBoBgkqhkiG9w0BBwEwHgYJYIZIAWUDBAEuMBEEDBBBaIpm9r4I0aTEBQIBEIA7R5I2OKCzS6Z4YGhsjwRPgBNvLSmHidW0DMfYQFNbwqQmtYtfgC6bjBOAGL4ctzC5NU9X2ax%2FmX5zhMoAB2F3cy1rbXMAS2Fybjphd3M6a21zOmV1LXdlc3QtMTo3MDk1ODc4MzUyNDM6a2V5LzQ2MzBjZTZiLTAwYzMtNGRlMi04NzdiLTYyN2UyMDYwZTVjYwC4AQICAHi9bVMAkme4qVQX1fQHo6ePw3H40A7cGfz7yrmSfBWMXgH27JBoi863WBGDrL1467fWAAAAfjB8BgkqhkiG9w0BBwagbzBtAgEAMGgGCSqGSIb3DQEHATAeBglghkgBZQMEAS4wEQQMxnMiFDcqY%2BAxEolfAgEQgDvlC%2BNCbhu%2BZF86X8D9H2LwTSC9CnLtReQ6nEle8RYEchND6Th6%2BgFcPLpAIaMu7I0nmEvIuBLVfff8tAAHYXdzLWttcwBLYXJuOmF3czprbXM6dXMtZWFzdC0xOjcwOTU4NzgzNTI0MzprZXkvNmMxMjBiYTAtNGNkNS00OTg1LWI4MmUtNDBhMDQ5NTJjYzU3ALgBAgIAeDYASx0XCjkny4iLV6vz%2BKtEGSGT6kdt0QRpkn6D%2FlVEAel0eMV7tViWnULfMVwjsvkAAAB%2BMHwGCSqGSIb3DQEHBqBvMG0CAQAwaAYJKoZIhvcNAQcBMB4GCWCGSAFlAwQBLjARBAyeR65Dgn3g%2FA%2FbzO0CARCAO%2Bx8Zpfaw4NAMav7vCPRUPzubx%2B64b%2F3wF8qhzD4fVfSfJN3CDPLz%2BVDoH6ZWs%2FvcGhovhwT0gqfFLnAAgAAAAAMAAAQAAAAAAAAAAAAAAAAAOpMPSNeR9z6YfCJuXGgFDv%2F%2F%2F%2F%2FAAAAAQAAAAAAAAAAAAAAAQAAADKA19qxq9M3r2Xfik%2F8SCUQCUc1BbfsA%2BabCwWzk65WTR%2F%2F1O4b9wHi8eC8o2TaqWFVev9lilEIOqpIz4E8ymB4vHw%3D&product=jira&product=confluence |
| Installation landing page loads | Done | Shows Ostryn, Jira + Confluence, permissions, support contact, and external-domain disclosure. |
| Privacy/terms pages written | Done locally | `docs/codegeist-privacy.md` and `docs/codegeist-terms.md`. |
| Privacy/terms pages publicly reachable | Done | Public repository pushed; both GitHub document URLs returned HTTP 200 after push. |
| Independent clean-site install test | Done | Installed Dec 18, 2026 from second account `papaandthejimjams@gmail.com` on fresh site `papasworkspace-25857694.atlassian.net` (Jira required + Confluence); evidence in `docs/evidence-independent-install/` and `docs/codegeist-judge-setup.md` §12. |
| Public YouTube video under 5 minutes | Old video live; fresh 3.3.0 pending upload | https://youtu.be/7Fu1oz6XsWA — 1:45, public, captioned (older 2.x). Fresh 3.3.0 walkthrough (2:48, captions) is recorded locally; upload to YouTube and swap the link before final submission. |
| Devpost fields completed | Done pending final video swap | Submitted at https://devpost.com/software/ostryn; category Apps for Business Teams; bonus selection Best app with Atlassian MCP; edited Dec 22 with judge quickstart, connectors, measured metrics, graph connector, product repo, and live validation evidence — final save after video link swap. |
| Fixture hygiene | Done | Expected verdicts moved to gitignored `fixtures/codegeist/expected_statuses.json`; demo API and repo expose no seeded answers; gitleaks pre-commit passes. |

## Post-submission actions (through judging, Jan 5 – Feb 3, 2027)

1. ~~Test the installation link from a second independent site/account~~ — done Dec 18, 2026.
2. Keep the deployed Fly service and Forge production installation healthy through judging — daily checks in `docs/codegeist-ops-runbook.md`.
3. If any UI copy or instructions drift, edit the Devpost submission before the deadline (Dec 22, 2026 12:00 PT).

## Validation copy useful for Devpost/interview

- Hero issue: `PLAT-33510`, request ref `DSR-2026-0011` (internal `case_11`), `INCOMPLETE`, four findings, audit hash prefix `4022e4f7c7092889` (v1) / `f0950d6383b6d80b…` (v2 re-audit, unchanged comparison).
- Remediation items: `PLAT-33514`, `PLAT-33515`, `PLAT-33516`, `PLAT-33517`.
- Controls: `PLAT-33511` (`DSR-2026-0014`, restore risk), `PLAT-33512` (`DSR-2026-0001`, complete), `PLAT-33513` (`DSR-2026-0533`, not applicable).
- Confluence receipt: `Ostryn deletion audit PLAT-33510`, page ID `4194305` in `SECOPS`.
