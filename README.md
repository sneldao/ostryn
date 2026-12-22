# Ostryn — Evidence-Backed Deletion Assurance for Jira (Codegeist 2026)

**Ostryn is an Atlassian Forge app** that audits whether a deletion request actually
deleted the person's data, then turns the evidence into owned remediation work inside
Jira (and optionally Confluence), with Rovo agent/MCP access for operators.

Submitted to **Codegeist 2026** (Apps for Business Teams): Devpost project at
https://devpost.com/software/ostryn · public captioned demo video at
https://youtu.be/7Fu1oz6XsWA (the fresh v5 walkthrough — 2:46, 1080p, illustrated human story, ElevenLabs voice/music, live Jira captures, captions — is
recorded and pending upload; swap this link when live) · public installation link in
[`docs/codegeist-judge-setup.md`](./docs/codegeist-judge-setup.md) (independently
install-tested from a second Atlassian account on December 18, 2026 — see
[`docs/evidence-independent-install/`](./docs/evidence-independent-install/)).

The Forge app was built during the Codegeist submission period on top of the Ostryn
deterministic audit engine. The app adds a Jira issue panel (**Ostryn deletion audit**),
Forge Remote integration with the hosted audit service
(`https://ostryn-codegeist.fly.dev`, strict FIT-verified Forge Remote auth), Jira writeback (receipt
comments, issue properties, idempotent remediation work items, issue links), optional
Confluence audit-receipt pages, a Rovo agent + reusable skill, Rovo actions, and a
`rovo:mcp` module. Demo requests are referenced by operator-facing request refs
(e.g. `DSR-2026-0011`) detected from the issue text; all demo data is fictional.

Run sheet, decision gates, and submission checklist: [`docs/codegeist-2026.md`](./docs/codegeist-2026.md).
Supporting docs: [competitive analysis](./docs/codegeist-competitive-analysis.md),
[security/privacy architecture](./docs/codegeist-security-architecture.md),
[judge setup](./docs/codegeist-judge-setup.md),
[demo-video script](./docs/codegeist-demo-script.md), [privacy](./docs/codegeist-privacy.md),
[terms](./docs/codegeist-terms.md).

## Background: the original deletion-audit engine

Ostryn began as an AI-powered deletion-audit agent for the HackerRank Orchestrate
October 2026 challenge ("Ghost Data Still Exists"). Northstar Shop lost $2.4M after a
"deleted" customer came back as a ghost. For every deletion request the engine
resolves the subject's current and historical identifiers, reconstructs the true state
of every system at `audit_at` from evidence (never from workflow claims), applies the
supplied retention policy, and produces the ordered findings, remediation plan, and
verification checks. Read [`problem_statement.md`](./problem_statement.md) for that
challenge contract and [`AGENTS.md`](./AGENTS.md) for the agent protocol. The original
batch path (`python3 code/main.py` → `output.csv`) is preserved and regression-tested.

---

## Live context and closed-loop verification

The deterministic engine can audit customer-owned evidence through a connector
interface instead of only the packaged fixture. See `code/connectors/`:

| Connector | Purpose |
|---|---|
| `sqlite-tenant` | Seedable sandbox tenant with live tables; supports explicitly confirmed sandbox remediation. |
| `postgres-tenant` | Customer Postgres (or compatible) database via psycopg 3; shares the tested tenant logic with the SQLite driver. |
| `s3-bundle` | S3-compatible bucket (AWS SigV4, stdlib-only) holding `workspace.json`; https/SSRF guards, size caps, env-based credentials. |
| `http-json` | Customer-hosted evidence endpoint returning a workspace bundle; enforces host allowlist, SSRF checks, timeouts, and size caps. |
| `workspace-bundle` | Lightweight demo/upload path for a self-contained JSON workspace. |

Postgres quick start:

```bash
pip install 'psycopg[binary]'
OSTRYN_PG_DSN='postgresql://user:pass@host:5432/tenant' python3 - <<'PY'
import os, sys
sys.path.insert(0, "code")
from connectors.sql_tenant import PostgresTenantConnector
connector = PostgresTenantConnector(os.environ["OSTRYN_PG_DSN"])
collection = connector.collect("DSR-2026-0011")
print(collection.metadata["as_of"], collection.metadata["resource_ids"])
PY
```

S3 quick start: set `OSTRYN_S3_BUCKET`, `OSTRYN_S3_PREFIX`, `OSTRYN_S3_REGION`
and the credential variables, upload the same workspace bundle JSON as
`<prefix>/workspace.json`, then call `S3BundleConnector().collect(ref)`.

Connector records carry explicit `system_id` / `data_category`, so arbitrary
resource ids and schemas work without fixture naming conventions.

### One-command sandbox and proof

```bash
python3 code/sandbox.py demo --db runs/sandbox_tenant.sqlite
```

This seeds a small tenant (INCOMPLETE, COMPLETE, NOT_APPLICABLE, and a decoy
case), audits the incomplete case, applies every ordered remediation step with
explicit confirmation, re-collects fresh evidence at a later cutoff, re-audits,
and asserts:

- `INCOMPLETE -> COMPLETE` with a new receipt hash;
- every prior verification check passes on fresh evidence (`7/7`);
- controls stay `COMPLETE` / `NOT_APPLICABLE` and the decoy stays isolated.

Step-by-step commands:

```bash
python3 code/sandbox.py init --db runs/sandbox_tenant.sqlite
python3 code/sandbox.py audit --db runs/sandbox_tenant.sqlite --ref case_9101 --out receipt.json
python3 code/sandbox.py remediate --db runs/sandbox_tenant.sqlite --ref case_9101 --confirm
python3 code/sandbox.py verify --db runs/sandbox_tenant.sqlite --ref case_9101 --previous receipt.json
```

### Verification and Jira closure gate

- `code/verification.py` compares a re-audit against the prior receipt and emits
  per-check PASS/FAIL with fresh evidence citations and a new receipt hash.
- The HTTP service exposes `POST /v1/workspace/verify` and `GET /v1/preflight`;
  uploaded workspace bytes are no longer retained in a process-wide cache.
- The Forge panel adds **Re-run and verify**, plain-language findings, audit
  history, a preflight self-check, and a `jira:workflowValidator` that blocks
  closing an INCOMPLETE request until verification passes.
- Re-running a workspace audit with an updated bundle compares it to the stored
  receipt automatically.
- A **project page** (`Ostryn deletion audit queue`) lists all open
  `ostryn-remediation` work and doubles as a fallback entry surface: run an
  audit by issue key or request reference even if an issue panel ever fails.
- Rovo exposes `verify-remediation` as an action and MCP tool, and the
  `deletion-audit-review` skill documents the closed loop.
- Teamwork Graph ingestion/search handlers and graph scopes are in place; the
  `graph:connector` module block ships in `forge/manifest.teamwork-graph.example.yml`
  pending live validation (Atlassian's deploy validator currently rejects the
  app-native connector manifest). Handlers ingest minimized receipts (verdict,
  fingerprints, systems — no subject identifiers) as documents associated with
  their Jira issues; audit behavior is unaffected when absent.

### Built-in workspace closure demo (no JSON editing)

Open **Bring your own evidence workspace** in the panel and use the two example
buttons:

1. **Load incomplete example** → **Run audit on my workspace** → `INCOMPLETE` with
   two findings (search record + active data flow) and evidence hashes from the
   supplied bundle.
2. **Load remediated example** → **Run audit on my workspace** → the stored
   receipt is compared automatically and the result flips to `COMPLETE` with
   verification `PASS` on fresh evidence. `fixtures/codegeist/workspace_template.json`
   and `fixtures/codegeist/workspace_template_remediated.json` are the two bundles;
   `GET /v1/workspace/examples/{kind}` serves them to the Forge resolver.

### Forge Remote authentication

The service accepts a verified Atlassian Forge Invocation Token (FIT) bearer
instead of only a static secret. Fit verification checks the JWT signature against
Atlassian's JWKS, the `forge/invocation-token` issuer, the app-id audience, and
expiry (`service/forge_auth.py`). Set `OSTRYN_REQUIRE_FIT=true` on the remote
service, with `OSTRYN_FORGE_APP_ID` overriding the default app audience when
needed, to reject requests without a valid FIT. The legacy shared token remains
only as a transitional/local fallback when FIT is not required. The production
service has enforced `OSTRYN_REQUIRE_FIT=true` since the Dec 22, 2026 deploy,
verified live from both the owner site and the independent `papajams` site
(evidence: `docs/evidence-live-canary/`).

Run tests:

```bash
python3 -m unittest discover -s tests
cd forge && npm test && npm run build:panel && npx forge lint
```

---

## Architecture

```
code/
├── main.py              Entry point: python3 code/main.py → writes output.csv
├── datasource.py        Data-source abstraction: CSV files or Appwrite TablesDB
├── seed_appwrite.py     Provisions the Appwrite schema + ingests the dataset
├── identity.py          Email → user_id + full current/historical identifier set
├── evidence.py          Parses every evidence format into typed observations
├── audit.py             Policy engine + state reconstruction + step assembler
├── llm.py               Tiered LLM client (Neon gateway, Respan-traced)
├── tools.py             AuditToolbox: per-case investigative tools over the engine
├── agent.py             AuditAgent: LLM tool-calling loop w/ guardrails + replay
├── respan_smoke.py      Standalone gateway/tracing wiring test
├── evaluation/
│   └── main.py          Scoring harness vs labelled sample answers
web/
├── index.html           Deletion-audit explorer (reads TablesDB directly)
├── app.js               Appwrite Web SDK client
└── styles.css
```

### Pipeline (per case)

1. **Identity resolution** (`identity.py`) — the request email may be current or
   historical. Both `user_identities.csv` and every email change in
   `user_audit_log.csv` feed the identifier set (emails, phones, email hashes, names).
   Verified: **100% resolution across all 550 requests** (32 sample + 518 evaluation).
   `email_hash` is confirmed to be `sha256(email)`, so hashes link evidence directly.
2. **Evidence parsing** (`evidence.py`) — one typed *observation* per resource sighting,
   tagged with the `file_id`/`activity_id` that proves it and two timestamps:
   `avail_at` (when the evidence item became available) and `obs_at` (when the resource
   was observed). Formats handled:
   - **SQL snapshots** executed in in-memory SQLite — primary, read, regional,
     reporting, and failover replicas are compared for replication drift; table +
     `snapshot_scope` coverage enables *absence by omission* proofs
   - **JSON bundles/exports** (`service_resource_export_*`, `customer_data_snapshot_bundle_*`,
     `security_audit_ledger_*`, `customer_export_*`, `connector_configurations_*`)
   - **Service logs** — four dialects (key=value, JSON-line, bracketed, pipe-delimited),
     grouped by `trace_id`/`requestId` so related lines merge into one observation
   - **PDFs** via `pypdf`, **PNG consoles** via the vision model tier
   - **`system_activity.csv`** — state-establishing rows only
     (`CHECK_DATA_FLOW`, `CHECK_RESTORE_ACCESS`, `RESTORE_BACKUP`, `LINK_RESOURCE_IDENTITY`);
     plain `SUCCESS` outcomes are treated as claims, never as proof
3. **Resource→subject linking** (`audit.py`) — a resource belongs to the subject when any
   evidence item shows it with one of the subject's identifiers (exact match; names are
   excluded because decoys reuse similar names). Resources already stripped of
   identifiers (deleted profiles, anonymized analytics) are linked through the
   deletion-worker batch in the case's `reported_at` window by elimination.
4. **State reconstruction** — the latest observation with `avail_at ≤ audit_at` and
   `obs_at ≤ audit_at` decides each resource's state; any replica still violating at that
   instant wins (replica drift). Nothing after `audit_at` is ever consulted.
5. **Policy application** — `deletion_rules.csv` maps each of the 15 categories
   (including `ACCOUNT_TOMBSTONE`, `SECONDARY_IDENTIFIER`, `SUPPORT_MESSAGE` vs
   `SUPPORT_ATTACHMENT`, `DATA_FLOW`, `BACKUP_ARCHIVE`) to its required treatment.
6. **Step assembly** — deterministic ordering: `FINDING` → `REMEDIATION` → `VERIFICATION`,
   then the operation order from the problem statement, then `system_id`, `resource_id`.
   Proposed remediation and post-remediation verification steps use `evidence_id: ""`.

### Data backends (`datasource.py`)

Every logical table — deletion requests, user identities, the identity audit
log, the system-activity stream, deletion rules, the evidence manifest, and the
evidence **file bytes themselves** (base64 in a `content_b64` column) — is read
through a pluggable source:

| Backend | Select with | Use |
| --- | --- | --- |
| `CsvSource` | `--source csv` (default) | original local `dataset/` reads |
| `AppwriteSource` | `--source appwrite` | everything served from Appwrite TablesDB |

The Appwrite database (`ostryn`) holds nine tables mirroring the dataset plus
`audit_results`, which `main.py --push` upserts per `case_id`. The `web/`
explorer reads `deletion_requests`, `audit_results`, `deletion_rules`, and
`evidence_files` directly from TablesDB (public-read permissions) — the
dashboard has no backend of its own.

### Agent layer (`agent.py` + `tools.py`)

`AuditAgent` investigates one case per run through a tool-calling loop: the model
chooses which tools to invoke (`classify_request`, `resolve_identity`,
`linked_resources`, `inspect_resource`, `batch_activity`, `policy_assessment`),
reads the observations, and finalizes with a verdict + rationale. Guardrails:
12-iteration cap, JSON-action validation with a correction turn, and a verdict
consistency check — the deterministic policy engine owns state reconstruction,
so a contested `finalize` is challenged once and recorded as a divergence.
`python3 code/main.py --agent case_01 case_09 ...` runs it (13/13 agreement with
the engine on the validated set); `--agent --offline` replays the canonical tool
sequence via `ScriptedInvestigator` as a parity check of the whole tool layer.

### LLM usage (`llm.py`)

| Tier | Default model | Use |
| --- | --- | --- |
| `bulk` | `gpt-5-4-nano` | `request_text` intent classification (deletion vs access/correction/export/marketing) |
| `judge` | `claude-sonnet-4-5` | Agent investigator (per-case tool-calling loop) |
| `vision` | `claude-sonnet-4-5` | PNG console evidence extraction |

All calls go through the Neon AI Gateway and are auto-traced by Respan; every call is
also appended to `runs/usage.jsonl`, which feeds `usage_report.md` (model calls, tokens,
cost). Overrides: `MODEL_BULK`, `MODEL_JUDGE`, `MODEL_VISION`.

---

## Measured impact

`python3 scripts/impact_metrics.py` writes `evaluation/impact_metrics.md` from
participant-facing data only. Current measured numbers: **64.2% of workflow
`COMPLETE` claims are contradicted by evidence** (163/254 across the 518-case
benchmark), full-pipeline engine cost of **1.1 ms per request**, and the
scripted closed loop proving `INCOMPLETE -> COMPLETE` with **7/7 verification
checks passing** on fresh evidence.

## Clean product repository

`scripts/build_product_repo.sh` builds `dist/ostryn-product/` — a product-only
copy (engine, connectors, service, Forge app, public docs, tests, metrics)
with the 518-case evaluation benchmark removed. The bundled demo dataset keeps
the public sample set plus the `case_533` control so the service and tests run
unchanged (54 tests pass in the clean copy; one regression-only test skips by
design). The clean copy is published at
https://github.com/sneldao/ostryn-codegeist.

## Cold-read and pilot evidence

- `docs/cold-read-test.md` — 4 independent synthetic cold readers; 4/4 stated
  the deletion-assurance wedge correctly (not a PII scanner). Human cold read
  still pending.
- `docs/pilot-protocol.md` — protocol for a real operator session plus a
  labelled internal simulated baseline (automated timings only, not a customer
  pilot).
- Fresh v5 walkthrough video (2:46, 1080p, illustrated human story + ElevenLabs voice/music, live Jira captures, captions) has been recorded at `videos/codegeist-demo/renders/ostryn-codegeist-demo-v5-final.mp4`; public
  YouTube upload and link swap in Devpost/docs are the remaining owner actions
  before final submission.

## Progress

### Done

- ✅ Identity resolution — 100% coverage, historical identifiers included
- ✅ All six evidence formats parsed with provenance (`file_id`/`activity_id`) and timestamps
- ✅ Policy engine covering all 15 `deletion_rules.csv` categories
- ✅ Deterministic step assembler conforming to the output contract (§6.3–6.4)
- ✅ Scoring harness with per-case verbose diffs
- ✅ LLM intent classification (bulk tier, cached) — detects the 10 `NOT_APPLICABLE`
  requests (case_533–542); audit-follow-up phrasings handled by rule
- ✅ LLM vision pass over the 11 PNG consoles (vision tier, cached per `file_id`)
- ✅ Dataset deep-dive: generator linkage patterns identified (worker-batch windows,
  status↔result pairing, analytics ordering), decoy corpora mapped

### Sample evaluation (32 labelled cases)

| Metric | Score |
| --- | --- |
| Status accuracy | **100%** (32/32) |
| Field accuracy | 97.6% |
| Evidence accuracy | 97.9% |
| Step precision | 96.8% |
| Step recall | 95.3% |
| Sequence accuracy | 87.5% (28/32) |

Residual gaps trace to generator-internal IDs absent from participant data
(see `code/evaluation/evaluation_report.md`).

### Final state

- Full 518-case run → root `output.csv` (153 COMPLETE / 355 INCOMPLETE / 10 NOT_APPLICABLE)
- `code/evaluation/evaluation_report.md` — metrics, 3 custom evaluation cases,
  failures found & improvements made
- `code/evaluation/usage_report.md` — per-model calls/tokens/cost from `runs/usage.jsonl`
  (406 calls, ~104k tokens, ≈$0.14 total)

### Remaining before final Codegeist submission

1. Upload the fresh v5 walkthrough (2:46, captions) to YouTube as public, then
   replace the old `https://youtu.be/7Fu1oz6XsWA` link in the Devpost video field
   and in `README.md`, `docs/codegeist-devpost-draft.md`,
   `docs/codegeist-ops-runbook.md`, `docs/codegeist-demo-script.md`,
   `docs/codegeist-judge-setup.md`, and the published product repo.
2. Save/submit the final Devpost entry before Dec 22, 2026 12:00 PT and verify the
   public page, install link, product repo, and video render.
3. Push the merged `main` branch to `personal` (the clean product copy is already
   built/published at https://github.com/sneldao/ostryn-codegeist; rebuild with
   `scripts/build_product_repo.sh` after any further edits).

The original HackerRank batch artifacts remain at root `output.csv` (518 rows,
validated) and `code/evaluation/`; package them separately only if also submitting
to that challenge.

---

## Quick Start

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
python3 code/main.py                 # writes output.csv (518 rows)
python3 code/evaluation/main.py      # scores the 32 sample cases
```

### Run on Appwrite TablesDB

```bash
# .env: APPWRITE_ENDPOINT / APPWRITE_PROJECT_ID / APPWRITE_API_KEY
python3 code/seed_appwrite.py        # create schema + ingest dataset & evidence
python3 code/main.py --source appwrite --offline --push
python3 -m http.server -d web 8080   # → http://localhost:8080 dashboard
```

## Dataset

All participant-facing files are in `dataset/` (see `problem_statement.md` for the full
descriptions). Evidence lives under `dataset/evidence/` as PDFs, PNGs, logs, JSON,
plain text, and SQLite-compatible SQL snapshot exports. Only `deletion_requests.csv`
requires predictions; the other files provide identity, policy, activity, and evidence
context. Organizer-only truth is never read.
