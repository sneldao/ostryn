# Cold-read test — Devpost draft

**Method:** four independent reader sessions with no prior context were given
**only** `docs/codegeist-devpost-draft.md` (no repo access, no prompt about
what the product is) and asked to state (1) what the product does, (2) how it
differs from a PII scanner / audit-log viewer / checklist app, and (3) what is
missing before trusting it on a real request.

**Important limitation:** these were independent AI readers, not human
operators. They are a cheap signal for clarity, not a substitute for the
5-operator usability study still listed as pending. A human cold read (n≥10)
is still required before final submission.

## Result: 4/4 stated the wedge correctly

| Reader | Stated the core claim correctly? | Named the difference from a PII scanner? | Flagged gap |
|---|---|---|---|
| 1 | Yes — "reconstructs at the audit timestamp what records and recreation paths still hold the subject's data… returns INCOMPLETE/COMPLETE/NOT_APPLICABLE, writes a hashed receipt… files owned remediation work" | Yes — "a PII scanner finds identifiers; a checklist app records that someone ticked a box. Neither establishes whether deletion happened or can be undone." | "The engine only audits a supplied workspace bundle. There are no tenant connectors to customer systems of record." |
| 2 | Yes — "re-deriving state from time-bounded evidence instead of trusting the ticket's COMPLETE status" | Yes — evidence-cited verdict + owned remediation, never deletes production data itself | "'100% deletion-status accuracy' is on the 32-case public sample… the entire assurance rests on a ≤200 KB hand-built JSON evidence workspace — not real systems of record." |
| 3 | Yes — "closes the gap between a workflow saying COMPLETE and the provable state… recreation paths, and owned remediation before anyone signs off" | Yes — "No — it audits deletion completeness across systems of record and recreation paths, not content for identifiers." | Wants "real connectors to our systems of record" and retention/isolation terms. |
| 4 | Yes — "doesn't detect identifiers in content, it proves whether deletion happened across systems of record; audit-log viewer… reconstructing state from time-bounded evidence; checklist app… evidence-backed, owned, idempotent remediation work with verification criteria" | Yes | — |

**Clarity score:** 4/4 (target was 10/10 human readers; synthetic n=4 passes
the wedge test, but human validation is still open).

## Gaps the cold readers surfaced (and the fixes applied)

1. **"Hand-built JSON workspace only / no tenant connectors."**
   Fixed in the Devpost: added a connectors section describing the SQLite
   sandbox tenant, Postgres connector, S3-compatible SigV4 connector, HTTP/JSON
   evidence endpoint, and workspace upload; noted arbitrary schemas via
   explicit `system_id` / `data_category`, and the seedable sandbox proof.
2. **"100% accuracy is on the 32-case public sample."**
   Reworded: labelled 32-case sample is the accuracy benchmark; the 518-case
   benchmark is a zero-diff regression suite; the measured product outcome is
   the 64.2% false-COMPLETE catch rate (163/254) plus the 7/7 verification
   closure proof, with method in `evaluation/impact_metrics.md`.
3. **"What leaves Atlassian / retention terms?"**
   Already covered in the draft; added a pointer to the security/privacy docs
   and the clean product repository.

## What to do next (human test)

Run the 5–10 person cold read with the same three questions, timing each
person to first correct statement of the wedge. Record verbatim answers here;
do not prompt them with "deletion assurance" or "not a PII scanner".
