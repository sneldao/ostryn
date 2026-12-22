"""Connector adapter for a pre-built evidence workspace bundle (demo mode)."""

from __future__ import annotations

from typing import Any

from connectors.base import Collection, Connector, ConnectorConfigError
from workspace import WorkspaceError, parse_workspace_bundle


class WorkspaceConnector(Connector):
    name = "workspace-bundle"
    supports_remediation = False

    def __init__(self, payload: Any) -> None:
        self.payload = payload

    def validate_config(self) -> None:
        if not isinstance(self.payload, dict):
            raise ConnectorConfigError(
                "workspace bundle must be a JSON object with 'tables' and 'files'"
            )
        try:
            parse_workspace_bundle(self.payload)
        except WorkspaceError as exc:
            raise ConnectorConfigError(str(exc)) from None

    def collect(self, subject: str, *, as_of: str | None = None) -> Collection:
        try:
            tables, files = parse_workspace_bundle(self.payload)
        except WorkspaceError as exc:
            raise ConnectorConfigError(str(exc)) from None
        return Collection(
            tables=tables,
            files=files,
            source_type="workspace-bundle",
            metadata={"subject": subject, "as_of": as_of},
        )
