# Ostryn Codegeist privacy notice

Effective date: December 10, 2026

Ostryn is a Codegeist 2026 demonstration Forge app for evidence-backed deletion assurance. It is intended for evaluation with fictional demo data, not for production deletion authority or processing of real personal data.

## What the app processes

When an operator runs an audit, the Forge app may process:

- the Jira issue key and enough issue text to detect a demo deletion-request identifier such as `case_11`;
- the selected deletion-request identifier;
- deterministic audit results, evidence IDs, system IDs, resource IDs, receipt fingerprints, and remediation state returned by the audit service;
- the Confluence page ID and version when the optional receipt page is enabled.

The curated demo evidence workspace is fictional. Do not use this evaluation build with real people's personal data.

## Where data is stored

- Jira audit receipts are stored as issue properties and comments in the customer Jira site where the operator ran the audit.
- Optional audit receipt pages are stored in the customer Confluence site.
- The separate demonstration audit service may keep computed audit receipts in memory temporarily so a receipt can be retrieved after creation. It does not use customer data for advertising, sale, or model training.
- Runtime logs may contain operational metadata needed to debug failures. Secrets must not be logged.

## Sharing and access

The app does not sell or share personal data with third parties for marketing. Atlassian hosts the Forge app execution environment. Fly.io hosts the demonstration audit service. The demonstration service is protected by a shared service token and is intended only for hackathon evaluation.

## Retention

Customer-site receipts remain in the customer Jira or Confluence site until a site administrator or authorized user removes them. Temporary in-memory service state is discarded when the demonstration service restarts. This evaluation deployment is not a retention or archival service.

## Operator responsibilities

Do not connect this evaluation build to real production evidence or real personal data. Do not treat its remediation work items as authority to delete records. Use owning-system processes and obtain appropriate organizational approval before changing production data.

## Contact

For questions about this demonstration app, open an issue at <https://github.com/sneldao/ostryn/issues>.
