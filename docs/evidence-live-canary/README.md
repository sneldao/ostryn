# Live deployment canary — December 22, 2026

Production validation after deploying the WS1/WS2 slice (commit `8143c98`) to Fly
and Forge, followed by the 3.3.0 project-page deploy and queue hotfix:

- **Service:** `https://ostryn-codegeist.fly.dev`
  - Fly image `ostryn-codegeist:deployment-01MAFC9VE9YVM7CFXDTJ5DTQ12`
  - `/healthz` returns 200 with `cases_loaded: 550`, `auth_configured: true`,
    `strict_auth_required: true`, `fit_required: true`
  - unauthenticated `/v1/preflight` and `/v1/workspace/examples/incomplete` return 401
- **Forge:** production deployed from `8143c98` using Node 24 and
  `npx forge deploy -e production --no-verify` (owner account; documented
  `app.rovo` client-schema workaround).
- **Owner site (`one-atlas-vkpd.atlassian.net`, issue `PLAT-33510`):**
  - Panel preflight all clear under strict FIT (`550 demo cases loaded`).
  - Built-in workspace closure demo: `Load incomplete example` → `INCOMPLETE`;
    `Load remediated example` → `COMPLETE`, verification `PASS` 3/3 checks,
    `INCOMPLETE → COMPLETE`, receipt fingerprint changed.
  - Stored audit then restored to hero `DSR-2026-0011` (`case_11`) → `INCOMPLETE`,
    4 findings.
- **Independent account (`papajams.atlassian.net`, issue `KAN-1`):**
  - Panel preflight all clear under strict FIT and the new example buttons render.
  - Upgraded in place via Atlassian Administration to `Version 3 / Up-to-date`
    (app `3.3.0`) on 2026-12-22; `papasworkspace-25857694.atlassian.net` was also
    upgraded to `Version 3 / Up-to-date`.
  - Independent project-page canary on project `KAN`: page loaded under strict FIT,
    queue showed `No remediation work yet…`, and **Hero: incomplete** returned
    `INCOMPLETE` with 4 findings / 4 remediation / 6 verification checks
    (`2026-12-22-papajams-project-page.txt`).
- **Running project page (`one-atlas-vkpd`, upgraded to `Version 3 / Up-to-date` / app `3.3.0`):**
  - `Ostryn deletion audit queue` renders existing remediation items
    `PLAT-33514`–`PLAT-33517`.
  - **Hero: incomplete** quick action returned `INCOMPLETE` with 4 findings /
    4 remediation / 6 verification checks under strict FIT.
  - Queue search fixed to Jira's current `POST /rest/api/3/search/jql`.

Files:

- `2026-12-22-workspace-closure.txt` / `.png` — owner-site snapshot of the live
  closure result (`COMPLETE`, verification PASS, comparison).
- `2026-12-22-hero-restored.txt` — owner-site snapshot after restoring the hero
  `DSR-2026-0011` audit.
- `2026-12-22-papajams-fit-panel.txt` — independent-account panel snapshot under
  strict FIT.
- `2026-12-22-project-page-queue.txt` — owner-site snapshot of the 3.3.0 project
  page showing the remediation queue and the **Hero: incomplete** audit result.
- `2026-12-22-papajams-project-page.txt` — independent papa-account project-page
  snapshot after upgrade, showing the empty queue and **Hero: incomplete** audit.

These snapshots contain only fictional demo data and stable references.
