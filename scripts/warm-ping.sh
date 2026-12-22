#!/bin/sh
# One-shot warmth/monitor ping for the Ostryn Codegeist audit service.
# Schedule every 10 minutes during Codegeist judging (see
# docs/codegeist-ops-runbook.md). Exits non-zero if the service is unreachable
# or reports not-ok, so cron/mail or launchd logs surface an outage.
set -eu

url="${OSTRYN_HEALTHZ_URL:-https://ostryn-codegeist.fly.dev/healthz}"
body="$(curl -fsS --max-time 10 "$url")"
case "$body" in
  *'"ok":true'*) exit 0 ;;
  *) echo "warm-ping: unexpected body from $url: $body" >&2; exit 1 ;;
esac
