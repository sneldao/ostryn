# Ostryn Codegeist submission checklist

> Last updated: December 10, 2026 after Devpost submission.

**Submitted on Devpost.** The service, Forge production app, live Jira/Confluence writeback, remediation idempotency, Rovo agent, MCP tool exposure, public installation link, public demo video, and Devpost submission are complete. Independent second-account install test completed December 18, 2026 (see docs/codegeist-judge-setup.md §12 and docs/evidence-independent-install/); edits remain possible until the deadline.

## Hard gates

| Gate | Status | Evidence / remaining action |
|---|---|---|
| Runnable deterministic audit engine | Done | Local contract/service tests 17/17 passing. |
| Public audit service | Done | `https://ostryn-codegeist.fly.dev`; strict auth verified. |
| Forge production deployment | Done | App ID `382b4bcf-f2cf-4b5b-ac59-3e127033086a`; production deployed after runtime variables were set. |
| Production service token | Done | `OSTRYN_SERVICE_TOKEN` encrypted/masked in Forge. |
| Installed on validation site | Done | `one-atlas-vkpd.atlassian.net`, Jira required + Confluence connected, installation up-to-date. |
| Demo issues exist | Done | `PLAT-33510` through `PLAT-33513`. |
| Hero panel audit | Done | `case_11` returned `INCOMPLETE` through the real panel. |
| Jira comment/property writeback | Done | Comment `84900`; issue property `ostrynAudit` present. |
| Remediation creation | Done | `PLAT-33514` through `PLAT-33517`. |
| Remediation idempotency | Done | repeated panel/Rovo attempts created no duplicates. |
| Control cases | Done | `case_14` incomplete restore risk, `case_01` complete, `case_533` not applicable. |
| Confluence receipt | Done | `SECOPS` space ID `1867776`; page `4194305` contains verdict/hash/evidence details. |
| Rovo agent behavior | Done | stored audit, fresh read-only audit, evidence-boundary explanation, platform-confirmed remediation reuse. |
| Rovo MCP exposure | Done | `Audit deletion request` visible in Rovo Studio connected-app tools and added to a draft validation agent. |
| Sharing/installation link created | Done | https://developer.atlassian.com/console/install/382b4bcf-f2cf-4b5b-ac59-3e127033086a?signature=AYABeH0d4J3meYYv%2FzSD4IgSPv8AAAADAAdhd3Mta21zAEthcm46YXdzOmttczp1cy13ZXN0LTI6NzA5NTg3ODM1MjQzOmtleS83MDVlZDY3MC1mNTdjLTQxYjUtOWY5Yi1lM2YyZGNjMTQ2ZTcAuAECAQB4CxqLTo9l4lqXuFjNim1xJM%2Bp%2F3TVP9xHS2BrU5DRRucBzyRZMDXjBWtrjavEJd8w%2FAAAAH4wfAYJKoZIhvcNAQcGoG8wbQIBADBoBgkqhkiG9w0BBwEwHgYJYIZIAWUDBAEuMBEEDBBBaIpm9r4I0aTEBQIBEIA7R5I2OKCzS6Z4YGhsjwRPgBNvLSmHidW0DMfYQFNbwqQmtYtfgC6bjBOAGL4ctzC5NU9X2ax%2FmX5zhMoAB2F3cy1rbXMAS2Fybjphd3M6a21zOmV1LXdlc3QtMTo3MDk1ODc4MzUyNDM6a2V5LzQ2MzBjZTZiLTAwYzMtNGRlMi04NzdiLTYyN2UyMDYwZTVjYwC4AQICAHi9bVMAkme4qVQX1fQHo6ePw3H40A7cGfz7yrmSfBWMXgH27JBoi863WBGDrL1467fWAAAAfjB8BgkqhkiG9w0BBwagbzBtAgEAMGgGCSqGSIb3DQEHATAeBglghkgBZQMEAS4wEQQMxnMiFDcqY%2BAxEolfAgEQgDvlC%2BNCbhu%2BZF86X8D9H2LwTSC9CnLtReQ6nEle8RYEchND6Th6%2BgFcPLpAIaMu7I0nmEvIuBLVfff8tAAHYXdzLWttcwBLYXJuOmF3czprbXM6dXMtZWFzdC0xOjcwOTU4NzgzNTI0MzprZXkvNmMxMjBiYTAtNGNkNS00OTg1LWI4MmUtNDBhMDQ5NTJjYzU3ALgBAgIAeDYASx0XCjkny4iLV6vz%2BKtEGSGT6kdt0QRpkn6D%2FlVEAel0eMV7tViWnULfMVwjsvkAAAB%2BMHwGCSqGSIb3DQEHBqBvMG0CAQAwaAYJKoZIhvcNAQcBMB4GCWCGSAFlAwQBLjARBAyeR65Dgn3g%2FA%2FbzO0CARCAO%2Bx8Zpfaw4NAMav7vCPRUPzubx%2B64b%2F3wF8qhzD4fVfSfJN3CDPLz%2BVDoH6ZWs%2FvcGhovhwT0gqfFLnAAgAAAAAMAAAQAAAAAAAAAAAAAAAAAOpMPSNeR9z6YfCJuXGgFDv%2F%2F%2F%2F%2FAAAAAQAAAAAAAAAAAAAAAQAAADKA19qxq9M3r2Xfik%2F8SCUQCUc1BbfsA%2BabCwWzk65WTR%2F%2F1O4b9wHi8eC8o2TaqWFVev9lilEIOqpIz4E8ymB4vHw%3D&product=jira&product=confluence |
| Installation landing page loads | Done | Shows Ostryn, Jira + Confluence, permissions, support contact, and external-domain disclosure. |
| Privacy/terms pages written | Done locally | `docs/codegeist-privacy.md` and `docs/codegeist-terms.md`. |
| Privacy/terms pages publicly reachable | Done | Public repository pushed; both GitHub document URLs returned HTTP 200 after push. |
| Independent clean-site install test | Open / recommended | Not yet installed from a second judge-like account/site. |
| Public YouTube video under 5 minutes | Done | https://youtu.be/7Fu1oz6XsWA — 1:45, public, captioned. |
| Devpost fields completed | Done | Submitted at https://devpost.com/software/ostryn; category Apps for Business Teams; bonus selection Best app with Atlassian MCP. |

## Post-submission validation gaps

1. Ideally, test the installation link once from a second independent site/account.
2. Keep the deployed Fly service and Forge production installation healthy through judging.
3. If any UI copy or instructions drift, edit the Devpost submission before the deadline.

## Validation copy useful for Devpost/interview

- Hero issue: `PLAT-33510`, `case_11`, `INCOMPLETE`, four findings, audit hash prefix `4022e4f7c7092889`.
- Remediation items: `PLAT-33514`, `PLAT-33515`, `PLAT-33516`, `PLAT-33517`.
- Controls: `PLAT-33511` (`case_14`, incomplete restore risk), `PLAT-33512` (`case_01`, complete), `PLAT-33513` (`case_533`, not applicable).
- Confluence receipt: `Ostryn deletion audit PLAT-33510`, page ID `4194305` in `SECOPS`.
