"""Backward-compatible imports for the SQLite tenant connector.

The driver-agnostic implementation (shared with the Postgres connector) lives
in ``connectors.sql_tenant``.
"""

from __future__ import annotations

from connectors.sql_tenant import (
    CONTROL_TABLES,
    LIVE_TABLES,
    POSTGRES_DDL,
    SCHEMA,
    SQLITE_DDL,
    PostgresTenantConnector,
    SQLTenantConnector,
    SQLiteTenantConnector,
)

__all__ = [
    "CONTROL_TABLES",
    "LIVE_TABLES",
    "POSTGRES_DDL",
    "SCHEMA",
    "SQLITE_DDL",
    "PostgresTenantConnector",
    "SQLTenantConnector",
    "SQLiteTenantConnector",
]
