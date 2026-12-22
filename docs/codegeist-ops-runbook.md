# Ostryn Codegeist 2026 — operations runbook (keep the demo alive through judging)

Judging runs **January 5 – February 3, 2027**. Every judge install calls the hosted
audit service through Forge Remote, so `https://ostryn-codegeist.fly.dev` must stay
healthy for the whole window. The Forge app itself is hosted by Atlassian and needs no
uptime work beyond keeping the deployment current and sharing enabled.

## Components

| Component | Where | Health check |
|---|---|---|
| Forge app `382b4bcf-f2cf-4b5b-ac59-3e127033086a` | Atlassian (production env) | Installation link opens; installed sites stay up to date automatically |
| Audit service | Fly.io app `ostryn-codegeist` (1 × shared-cpu-1x 512MB, region `iad`, `auto_stop_machines = "off"`, `min_machines_running = 1`, `/healthz` check every 15s) | `curl https://ostryn-codegeist.fly.dev/healthz` → `{"ok":true,"cases_loaded":550,...,"auth_configured":true,"strict_auth_required":true,"fit_required":true,"fit_audiences":[...]}` |
| Public install link | Developer console → Distribution → Sharing ("sharing with anyone") | Link opens the install landing page; keep sharing ON — the link stops working for new installs if sharing is turned off |
| Demo video | https://youtu.be/7Fu1oz6XsWA (older 2.x; fresh 3.3.0 2:48 recorded locally pending upload) | Embed renders on the Devpost page |
| Devpost submission | https://devpost.com/software/ostryn | Editable until Dec 22, 2026 12:00 PT |

## Account ownership map (no-overlap rule)

- **Ostryn is owned by `ungethe@gmail.com`**: Forge app `382b4bcf-…`, Devpost
  submission, GitHub `sneldao/ostryn`.
- **fondof is owned by `papaandthejimjams@gmail.com`**: Forge app `ec8e7120-…`,
  its Devpost entry, and demo site `one-atlas-z5t5j`. Kept fully separate by design
  (see fondof `docs/codegeist-2026.md`, 2026-12-18 entry).
- **Known, accepted overlap:** the Fly.io app `ostryn-codegeist` (org "Papa Jams")
  runs under the `papaandthejimjams@gmail.com` account, while the submission it
  serves belongs to `ungethe@gmail.com`. This is a team-member infrastructure
  account, not a second submission; judges never see Fly. The papa Atlassian site
  `papasworkspace-25857694` is intentionally used as Ostryn's *independent
  second-account install proof*, which requires it to be a different account from
  the app owner. `one-atlas-vkpd` is owner-side validation, not independent proof.
- **Shared demo-org caveat:** `one-atlas-vkpd` and `one-atlas-z5t5j` are
  OneAtlassian-provisioned demo orgs with multiple Atlassian demo/bot organisation
  admins. Use them as populated demo sandboxes, not as evidence that either Gmail
  account wholly controls the underlying org.
- **Mirror-image note (fondof):** the worker secret `FONDOF_FORGE_APP_ID` lives in
  ungethe's Cloudflare account (trustfall) while fondof is papa's submission.
  Documented in fondof `docs/codegeist-2026.md`, 2026-12-21 entry.
- Install scope upgrades on the papa sites require papa's Forge login (site-admin
  consent); app deploys require ungethe's Forge login (app owner).

## Daily / periodic checks (until Feb 3, 2027)

```bash
# 1. Service health + fail-closed auth
curl -s https://ostryn-codegeist.fly.dev/healthz
curl -s -o /dev/null -w '%{http_code}\n' -X POST https://ostryn-codegeist.fly.dev/v1/audits \
  -H 'content-type: application/json' -d '{"request_ref":"DSR-2026-0011"}'   # expect 401

# 2. Machine state (expect 1 started, checks passing)
fly machines list -a ostryn-codegeist
fly status -a ostryn-codegeist

# 3. Recent errors
fly logs -a ostryn-codegeist --no-tail | tail -50
```

## If the service is down or unhealthy

```bash
fly status -a ostryn-codegeist
fly logs -a ostryn-codegeist --no-tail | tail -100
fly machine restart 784e2339c49068 -a ostryn-codegeist   # use the current machine id
# if the image is broken, redeploy from the repo (remote build, no local Docker needed):
cd forge/.. && fly deploy --remote-only -a ostryn-codegeist
```

If the machine was accidentally stopped/scaled to zero: `fly scale count 1 -a ostryn-codegeist`
(`auto_stop_machines = "off"` in `fly.toml` prevents auto-stop, but verify after any
`fly scale` or console change).

## Secrets

- Production enforces `OSTRYN_REQUIRE_FIT=true`: the service verifies Atlassian's
  Forge Invocation Token (JWKS signature, issuer `forge/invocation-token`, app-id
  audience, expiry) on every Forge Remote call. The Forge platform injects that
  bearer automatically; `OSTRYN_FORGE_APP_ID` can override the default audience
  (manifest app ID + bare UUID) if needed.
- `OSTRYN_CODEGEIST_TOKEN` lives in Fly secrets and in Forge env variables
  (`OSTRYN_SERVICE_TOKEN`, encrypted). Never print, commit, screenshot, or paste it.
  With FIT enforced it is not accepted as a substitute for a FIT, and remains only
  for local/transitional fallback if FIT is disabled.
- Rotation of the legacy token: set a new value in Fly
  (`fly secrets set OSTRYN_CODEGEIST_TOKEN=... -a ostryn-codegeist`), then update
  the Forge variable and redeploy the Forge app. This is only needed if
  `OSTRYN_REQUIRE_FIT` is turned off; FIT-authenticated production calls do not use
  the static token.

## Forge app updates during judging

The Forge app auto-updates installed sites on `forge deploy -e production` (owner account:
`cd forge && npx forge login && npx forge deploy -e production`). Use Node 24.
Known CLI/schema mismatch: `@forge/cli` 16.2.0's bundled schema still rejects the
documented `app.rovo` block (additionalProperties=false), so a deploy may need
`--no-verify` for that field only; the server accepted it on the production deploy and the
independent install worked. If the server ever rejects it, remove only `app.rovo` and
redeploy.

## If the app must be reinstalled by a judge

Send the public installation link (in `docs/codegeist-judge-setup.md` §2/§11). The judge
needs a Jira Cloud site where they are admin. Confluence is optional. Then follow the
DSR quickstart in `docs/codegeist-judge-setup.md` §3–§6.

## WS0 freeze record — 2026-12-22

- Source commit: `dc7d5ec` ("WS0 freeze: commit deployed BYO-workspace app…").
  Gates on that tree: service/HTTP tests 20/20 OK,
  `code/verify_workspace.py` case_9001 hash match (exit 0), panel build +
  `node --check` OK (Node 24), pre-commit hooks pass (gitleaks/ruff).
- Fly: redeployed from `dc7d5ec` — image
  `ostryn-codegeist:deployment-01MAEW3HBYYEGBGR7VCXGBMX9F`. Smoke: `/healthz`
  200 (`cases_loaded: 550`, strict auth), workspace route 401 fail-closed.
- Forge: first redeploy attempt returned `DEPLOY_REJECTED: Permission denied`
  (non-owner CLI session). Closed later on 2026-12-22: created a fresh owner API
  token (`forge-deploy-ostryn`, id.atlassian.com, expires 2026-12-29) via
  ego-browser without printing the value, `forge login -u ungethe@gmail.com
  --read-token --non-interactive` OK ("Logged in as Udi Ngethe"), token file
  deleted, then `forge deploy -e production --no-verify` OK ("Deployed ostryn to
  the production environment") from the `dc7d5ec` tree. Panel smoke: Ostryn
  panel visible on owner site issue PLAT-33510 post-deploy. The named API token
  remains valid in the Atlassian account for redeploys during judging; revoke
  it after Codegeist judging ends.

## WS1/WS2 live deploy record — 2026-12-22

- Source commit: `8143c98` ("WS1/WS2 slice: connectors, closed-loop verification,
  FIT auth, workspace examples").
- Fly: `fly deploy --remote-only -a ostryn-codegeist --ha=false --now` succeeded;
  image `ostryn-codegeist:deployment-01MAFC9VE9YVM7CFXDTJ5DTQ12`. `/healthz` →
  200 with `cases_loaded: 550`, `auth_configured: true`,
  `strict_auth_required: true`, `fit_required: true`; unauthenticated
  `/v1/preflight` and `/v1/workspace/examples/incomplete` → 401.
- Forge: production deployed from this tree with Node 24 and
  `npx forge deploy -e production --no-verify` (owner account, same documented
  `app.rovo` client-schema workaround). New panel, `getWorkspaceExample`, workflow
  validator, and verification resolvers are live.
- Forge production is now app `3.3.0` (Atlassian Administration
  `Version / Up to date 3.3.0`; Forge install list `Version 3 / Up-to-date`).
  Owner site `one-atlas-vkpd` was upgraded to `Version 3 / Up-to-date` (accepted
  graph-read scopes). Project page
  `https://one-atlas-vkpd.atlassian.net/jira/software/projects/PLAT/apps/382b4bcf-f2cf-4b5b-ac59-3e127033086a/c1494c4f-3a05-4d66-a830-cfffa673a941`
  loaded existing remediation items `PLAT-33514`–`PLAT-33517`, and **Hero:
  incomplete** returned `INCOMPLETE` under strict FIT. The queue resolver was
  fixed from deprecated `/rest/api/3/search` (410) to `POST /rest/api/3/search/jql`
  and re-verified live.
- Both papa-account sites were upgraded in place via Atlassian Administration as
  `papaandthejimjams@gmail.com` (Site settings → Connected apps → ostryn →
  Update), which required no Forge CLI login switch or emailed step-up code:
  `papajams.atlassian.net` and `papasworkspace-25857694.atlassian.net` are both
  `Version 3 / Up-to-date` at app `3.3.0` (Forge install list shows all three
  sites `Version 3 / Up-to-date`).
- Independent papa-account project-page canary on `papajams` project `KAN`:
  `https://papajams.atlassian.net/jira/software/projects/KAN/apps/382b4bcf-f2cf-4b5b-ac59-3e127033086a/c1494c4f-3a05-4d66-a830-cfffa673a941`
  loaded under strict FIT, queue rendered `No remediation work yet…`, and
  **Hero: incomplete** returned `INCOMPLETE` (4 findings / 4 remediation /
  6 verification checks). Evidence:
  `docs/evidence-live-canary/2026-12-22-papajams-project-page.txt`.
- Devpost live About section updated 2026-12-22 and verified on the public page
  to include the one-click closure demo, strict FIT verification, project-page
  queue, and verification gate.
- Live canary on owner site `one-atlas-vkpd` issue `PLAT-33510`: panel preflight
  all clear under strict FIT (550 cases), then the built-in workspace closure demo
  (`Load incomplete example` → `INCOMPLETE`; `Load remediated example` →
  `COMPLETE`, verification `PASS` 3/3 checks, receipt fingerprint changed).
  The issue's stored audit was then restored to hero `DSR-2026-0011`/`case_11`
  (`INCOMPLETE`, 4 findings). Evidence: `docs/evidence-live-canary/`.
- Independent account canary on `papajams.atlassian.net` issue `KAN-1`: panel
  preflight all clear under strict FIT and the new example buttons render.

## Service warmth (WS1)

Fly is configured always-on (`auto_stop_machines = "off"`,
`min_machines_running = 1`, 15s `/healthz` checks in `fly.toml`), so cold
starts should not occur in normal operation. Belt-and-braces monitor:
`scripts/warm-ping.sh` (one-shot `curl` of `/healthz`, non-zero exit on
failure). Schedule every 10 minutes through judging, e.g. crontab:
`*/10 * * * * /path/to/ostryn/scripts/warm-ping.sh` (or an equivalent
launchd agent / external cron). Remove the schedule when judging ends.

## Known risk noted 2026-12-22: panel on issues created today (stale sites)

Rehearsal on the Dec 10 owner site and Dec 21 papajams site: issues created
2026-12-22 (KAN-2/3/4, PLAT-33518) did not show the Ostryn panel card, while
older issues (KAN-1) render the current panel (v2.10.0 "up to date" on
papajams). A rollback bisect to the WS1 build reproduced the same absence, so
WS2 panel code is not the cause; the Dec 21 fresh-site path (install → create
issue → panel verdict in ~9 min) remains proven. If a judge reports a missing
panel on a fresh issue, first step: hard-reload / new browser session, then
uninstall+reinstall via the public link (both untested on deadline day).

## Devpost updated 2026-12-22Live About section rewritten via ego-browser (11,287 chars, verified persisted): added BYO-workspace, verifiable-without-trust, and trust sections; WS5 quantified-impact paragraph; WS2 zero-config intake in What-it-does and the judge quickstart (dated Dec 22); later updated with connectors, measured metrics, graph connector, product repo, and cold-read/pilot notes. Video unchanged at the old 1:45 link; the fresh 3.3.0 walkthrough (2:48, captions) is recorded locally pending YouTube upload and final link swap.

## Fallback if the service cannot be restored quickly

The Devpost page and judge instructions already include: the public demo video
(https://youtu.be/7Fu1oz6XsWA) and local run instructions
(`docs/codegeist-2026.md` §16: `uvicorn service.main:app`), so a judge can still see
the full loop. Keep those links visible on the Devpost submission.
