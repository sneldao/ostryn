#!/usr/bin/env bash
# Build a clean, product-only copy of the Ostryn repo.
#
#   scripts/build_product_repo.sh [output-dir]
#
# Non-destructive: everything is copied INTO the output directory (default
# dist/ostryn-product). HackerRank challenge artifacts (the 518-case dataset,
# problem statement, agent protocol, chat log), private premortem, scratch,
# run history, credentials and tool config are excluded, so the result is safe
# to publish as the product repository.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OUT="${1:-$ROOT/dist/ostryn-product}"

echo "Building product repo at $OUT"
if [ -d "$OUT/.git" ]; then
  # keep the product repo's own git metadata; replace everything else
  find "$OUT" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
else
  rm -rf "$OUT"
fi
mkdir -p "$OUT"

# --- files kept at the root --------------------------------------------------
for f in README.md requirements.txt requirements-codegeist.txt \
         Dockerfile.codegeist fly.toml .gitignore; do
  [ -f "$ROOT/$f" ] && cp "$ROOT/$f" "$OUT/"
done

# --- product source ----------------------------------------------------------
mkdir -p "$OUT/code" "$OUT/service" "$OUT/tests" "$OUT/scripts" \
         "$OUT/forge" "$OUT/fixtures" "$OUT/docs" "$OUT/evaluation"
cp -R "$ROOT/code/." "$OUT/code/"
cp -R "$ROOT/service/." "$OUT/service/"
cp -R "$ROOT/tests/." "$OUT/tests/"
cp -R "$ROOT/scripts/." "$OUT/scripts/"
cp -R "$ROOT/fixtures/codegeist" "$OUT/fixtures/codegeist"

# --- Forge app without node_modules -------------------------------------------
(cd "$ROOT/forge" && tar -cf - \
    --exclude node_modules --exclude .perch \
    manifest.yml manifest.teamwork-graph.example.yml package.json package-lock.json src skills static test) \
  | (cd "$OUT/forge" && tar -xf -)

# --- public docs only ----------------------------------------------------------
for f in codegeist-judge-setup.md codegeist-security-architecture.md \
         codegeist-privacy.md codegeist-terms.md codegeist-demo-script.md \
         codegeist-submission-checklist.md cold-read-test.md pilot-protocol.md; do
  [ -f "$ROOT/docs/$f" ] && cp "$ROOT/docs/$f" "$OUT/docs/"
done

# --- evaluation evidence -------------------------------------------------------
for f in impact_metrics.md evaluation_report.md usage_report.md; do
  if [ -f "$ROOT/evaluation/$f" ]; then
    cp "$ROOT/evaluation/$f" "$OUT/evaluation/"
  elif [ -f "$ROOT/code/evaluation/$f" ]; then
    cp "$ROOT/code/evaluation/$f" "$OUT/evaluation/"
  fi
done

# --- demo dataset without the 518-case evaluation benchmark ----------------------
# Keep the packaged fictional demo workspace the engine needs (identities,
# audit log, activity, rules, evidence manifest, evidence objects, and the
# public sample answers), but drop the 518 evaluation requests and the
# prediction template so only the public sample set + demo controls ship.
mkdir -p "$OUT/dataset"
for f in sample_deletion_requests.csv sample_output.csv user_identities.csv \
         user_audit_log.csv system_activity.csv deletion_rules.csv evidence_files.csv; do
  cp "$ROOT/dataset/$f" "$OUT/dataset/"
done
cp -R "$ROOT/dataset/evidence" "$OUT/dataset/"
/usr/bin/env python3 - "$ROOT/dataset/deletion_requests.csv" \
  "$OUT/dataset/deletion_requests.csv" <<'PYEOF'
import csv, sys
src, dst = sys.argv[1], sys.argv[2]
# demo controls referenced by the Forge demo API; the 518 evaluation requests
# stay in the development repository as a regression benchmark.
keep = {"case_533"}
with open(src, newline="") as f, open(dst, "w", newline="") as out:
    reader = csv.DictReader(f)
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames)
    writer.writeheader()
    writer.writerows(r for r in reader if r["case_id"] in keep)
PYEOF

# --- sanitize local absolute paths in copied docs ---------------------------------
find "$OUT" -type f \( -name '*.md' -o -name '*.sh' -o -name '*.py' \) -print0 2>/dev/null \
  | xargs -0 -I{} sh -c 'sed -i "" -e "s#/Users/[^/]*/Dev/[^ \"'"'"'\`)]*#<repo-root>#g" "$1" 2>/dev/null || sed -i -e "s#/Users/[^/]*/Dev/[^ \"'"'"'\`)]*#<repo-root>#g" "$1"' _ {} 2>/dev/null || true

# --- remove anything that must never ship --------------------------------------
rm -f "$OUT/fixtures/codegeist/expected_statuses.json" \
      "$OUT/fixtures/codegeist/vision_cache.json" 2>/dev/null || true
find "$OUT" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
find "$OUT" -name '*.pyc' -delete 2>/dev/null || true
rm -rf "$OUT/code/evaluation" 2>/dev/null || true

# --- privacy guard ---------------------------------------------------------------
SECRET_RE='sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY'
if grep -rIl --exclude-dir=node_modules --exclude=build_product_repo.sh -E "$SECRET_RE" \
     "$OUT" >/dev/null 2>&1; then
  echo "ERROR: possible secret material found in $OUT; aborting" >&2
  grep -rIl --exclude-dir=node_modules --exclude=build_product_repo.sh -E "$SECRET_RE" "$OUT" >&2
  exit 1
fi
if grep -q "case_533" "$OUT/dataset/deletion_requests.csv" && \
   [ "$(wc -l < "$OUT/dataset/deletion_requests.csv")" -gt 2 ]; then
  echo "ERROR: evaluation requests leaked into the product dataset" >&2
  exit 1
fi

# --- record the shape --------------------------------------------------------------
cat > "$OUT/PRODUCT_MANIFEST.md" <<'EOF'
# Product repository manifest

Built by `scripts/build_product_repo.sh` from the development repository.

Included: deterministic audit engine (`code/`), evidence connectors (SQLite
sandbox, Postgres tenant, S3-compatible bundle, SSRF-safe HTTP/JSON endpoint,
workspace bundle), closed-loop verification (`code/verification.py`), seedable
sandbox (`code/sandbox.py`), audit service with FIT verification (`service/`,
`service/forge_auth.py`), Forge app (`forge/` — issue panel with plain-language
findings, re-run verification and audit history, project-page audit queue, Rovo
agent/skill/actions/MCP with verify-remediation, workflow verification gate,
built-in incomplete/remediated workspace examples, and graph handlers/example
connector manifest), judge docs, tests, and impact metrics.

Dataset: the packaged fictional demo workspace ships as `dataset/` minus the
518-case evaluation benchmark — only the public sample set plus the
`case_533` not-applicable demo control remain, so the deployed audit service
and its tests run from this repository unchanged.

Excluded: the 518-case evaluation requests and prediction template, the
HackerRank problem statement, agent protocol/log, private premortem, scratch
and run history, tool configuration, secrets, and regression-only expectation
files (`expected_statuses.json`, vision cache). The full benchmark stays in
the development repository as a regression suite (`python3 code/main.py
--offline` must produce zero diffs against `output.csv`).
EOF

echo "Product repo built:"
find "$OUT" -maxdepth 1 | sort
echo
echo "Files: $(find "$OUT" -type f | wc -l | tr -d ' ')  Size: $(du -sh "$OUT" | cut -f1)"
