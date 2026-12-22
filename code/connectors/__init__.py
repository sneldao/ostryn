"""Evidence connectors for live tenant intake."""

from connectors.base import (
    Collection,
    Connector,
    ConnectorConfigError,
    ConnectorError,
)
from connectors.http_json import HTTPJSONConnector
from connectors.sqlite_tenant import SQLiteTenantConnector
from connectors.workspace import WorkspaceConnector

REGISTRY: dict[str, type[Connector]] = {
    WorkspaceConnector.name: WorkspaceConnector,
    SQLiteTenantConnector.name: SQLiteTenantConnector,
    HTTPJSONConnector.name: HTTPJSONConnector,
}

__all__ = [
    "Collection",
    "Connector",
    "ConnectorConfigError",
    "ConnectorError",
    "HTTPJSONConnector",
    "REGISTRY",
    "SQLiteTenantConnector",
    "WorkspaceConnector",
]
