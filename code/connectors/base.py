"""Connector contract for live evidence intake.

A connector turns a customer-owned system into the same evidence workspace
bundle the deterministic audit engine already understands. Connectors never
decide verdicts: they only collect evidence, validate their own configuration,
and (optionally) apply explicitly confirmed remediation in a sandbox.

Adding a source means implementing ``Connector`` and registering it in
``connectors.REGISTRY``; no audit-engine changes are required as long as the
collected records carry ``resource_id``, ``system_id`` and ``data_category``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


class ConnectorError(RuntimeError):
    """A connector failed in a way the operator can act on."""


class ConnectorConfigError(ConnectorError):
    """Configuration is missing or invalid; the message says how to fix it."""


@dataclass
class Collection:
    """A validated evidence workspace bundle plus provenance metadata."""

    tables: dict[str, list[dict[str, str]]]
    files: dict[str, bytes]
    source_type: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_bundle(self) -> dict[str, Any]:
        return {
            "tables": self.tables,
            "files": {
                path: blob.decode("utf-8") if isinstance(blob, bytes) else str(blob)
                for path, blob in self.files.items()
            },
        }


class Connector(ABC):
    """Stable interface every evidence source implements."""

    name: str = "connector"
    #: whether ``apply_remediation`` is implemented for this source
    supports_remediation: bool = False

    @abstractmethod
    def validate_config(self) -> None:
        """Raise ConnectorConfigError with an actionable message if unusable."""

    @abstractmethod
    def collect(self, subject: str, *, as_of: str | None = None) -> Collection:
        """Collect evidence for a request reference, email or stable subject id."""

    def verify_state(self, subject: str, *, as_of: str | None = None) -> Collection:
        """Re-collect fresh evidence for post-remediation verification.

        Default: identical to ``collect``. Connectors that can cheaply probe a
        narrower state set may override this.
        """
        return self.collect(subject, as_of=as_of)

    def apply_remediation(
        self,
        subject: str,
        step: dict[str, Any],
        *,
        confirm: bool = False,
        as_of: str | None = None,
    ) -> dict[str, Any]:
        """Apply one remediation step. Requires explicit operator confirmation.

        Production connectors should normally leave this unimplemented and let
        the owning system's human process act; the sandbox connector implements
        it so the full INCOMPLETE -> remediate -> COMPLETE loop is provable.
        """
        raise ConnectorError(
            f"connector '{self.name}' does not apply remediation; "
            "execute the step in the owning system and re-collect evidence"
        )
