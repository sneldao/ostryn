"""Evidence connectors for live tenant intake."""

from connectors.base import (
    Collection,
    Connector,
    ConnectorConfigError,
    ConnectorError,
)
from connectors.http_json import HTTPJSONConnector
from connectors.sql_tenant import PostgresTenantConnector, SQLiteTenantConnector
from connectors.workspace import WorkspaceConnector

REGISTRY: dict[str, type[Connector]] = {
    WorkspaceConnector.name: WorkspaceConnector,
    SQLiteTenantConnector.name: SQLiteTenantConnector,
    PostgresTenantConnector.name: PostgresTenantConnector,
    HTTPJSONConnector.name: HTTPJSONConnector,
}

__all__ = [
    "Collection",
    "Connector",
    "ConnectorConfigError",
    "ConnectorError",
    "HTTPJSONConnector",
    "PostgresTenantConnector",
    "REGISTRY",
    "SQLiteTenantConnector",
    "WorkspaceConnector",
]
