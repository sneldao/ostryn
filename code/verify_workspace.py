"""Local verifier: reproduce an Ostryn audit receipt without the remote service.

A judge can check the service's answer independently:

    python3 code/verify_workspace.py --bundle workspace.json --case case_9001

Recomputes the verdict, ordered steps, and integrity hashes from the evidence
bundle alone, using the same deterministic engine. If the recomputed audit hash
matches the receipt's `integrity.audit_hash`, the remote answer is reproducible
from the cited evidence. Exit code 0 = verified, 1 = mismatch, 2 = error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
if str(CODE_DIR) not in sys.path:
    sys.path.insert(0, str(CODE_DIR))

from workspace import WorkspaceError, build_workspace_service  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Recompute an Ostryn audit receipt from an evidence workspace."
    )
    parser.add_argument("--bundle", required=True, help="workspace bundle JSON file")
    parser.add_argument("--case", required=True, help="case_id to audit")
    parser.add_argument(
        "--receipt",
        help="optional receipt JSON from the service; compares audit_hash when given",
    )
    parser.add_argument(
        "--out", help="write the recomputed receipt to this path (default: stdout)"
    )
    args = parser.parse_args()

    try:
        bundle = json.loads(Path(args.bundle).read_text())
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: cannot read bundle: {exc}", file=sys.stderr)
        return 2

    try:
        service = build_workspace_service(bundle)
        recomputed = service.audit_case(args.case)
    except WorkspaceError as exc:
        print(f"error: invalid workspace: {exc}", file=sys.stderr)
        return 2
    except KeyError:
        print(f"error: case '{args.case}' not found in workspace", file=sys.stderr)
        return 2

    recomputed_hash = recomputed["integrity"]["audit_hash"]
    if args.receipt:
        try:
            receipt = json.loads(Path(args.receipt).read_text())
        except (OSError, json.JSONDecodeError) as exc:
            print(f"error: cannot read receipt: {exc}", file=sys.stderr)
            return 2
        claimed = (receipt.get("integrity") or {}).get("audit_hash")
        if not claimed:
            print("error: receipt has no integrity.audit_hash", file=sys.stderr)
            return 2
        if claimed == recomputed_hash:
            print(f"VERIFIED: audit_hash {recomputed_hash[:24]}… reproduces exactly.")
            print(f"verdict: {recomputed['deletion_status']}")
            return 0
        print("MISMATCH: recomputed hash differs from the receipt.")
        print(f"  receipt:    {claimed}")
        print(f"  recomputed: {recomputed_hash}")
        return 1

    if args.out:
        Path(args.out).write_text(json.dumps(recomputed, indent=2))
        print(f"recomputed receipt written to {args.out}")
    else:
        print(json.dumps(recomputed, indent=2))
    print(
        f"verdict: {recomputed['deletion_status']}  audit_hash: {recomputed_hash[:24]}…",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
