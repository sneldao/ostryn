"""HTTP/JSON evidence connector for customer-hosted endpoints.

The endpoint is expected to return the same workspace bundle shape used by the
demo path:

    GET {base_url}/evidence?subject=<request-ref-or-email>
    -> {"tables": {...}, "files": {...}}

Security boundaries enforced here:
* HTTPS required by default (HTTP only for loopback when allow_private=True);
* host must be explicitly allowlisted;
* DNS resolution rejects private/loopback/link-local/reserved targets unless
  allow_private=True (local mock/testing);
* redirects are not followed; timeouts and response-size caps are enforced.
"""

from __future__ import annotations

import ipaddress
import json
import socket
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from connectors.base import Collection, Connector, ConnectorConfigError, ConnectorError
from workspace import WorkspaceError, parse_workspace_bundle

MAX_RESPONSE_BYTES = 2 * 1024 * 1024
DEFAULT_TIMEOUT = 10.0


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        raise ConnectorError(
            f"evidence endpoint attempted a redirect ({code}); configure the "
            "final URL directly instead"
        )


def _is_private_address(host: str, port: int) -> bool:
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ConnectorError(f"cannot resolve evidence host {host!r}: {exc}") from None
    for info in infos:
        addr = info[4][0]
        ip = ipaddress.ip_address(addr)
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        ):
            return True
    return False


class HTTPJSONConnector(Connector):
    name = "http-json"
    supports_remediation = False

    def __init__(
        self,
        base_url: str,
        *,
        allowed_hosts: set[str] | list[str] | None = None,
        allow_private: bool = False,
        timeout: float = DEFAULT_TIMEOUT,
        max_bytes: int = MAX_RESPONSE_BYTES,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.base_url = str(base_url or "").strip().rstrip("/")
        self.allowed_hosts = {h.lower() for h in (allowed_hosts or [])}
        self.allow_private = allow_private
        self.timeout = timeout
        self.max_bytes = max_bytes
        self.headers = dict(headers or {})

    def validate_config(self) -> None:
        if not self.base_url:
            raise ConnectorConfigError(
                "evidence endpoint base_url is required, e.g. https://evidence.example.com"
            )
        parsed = urllib.parse.urlparse(self.base_url)
        if parsed.scheme not in {"https", "http"}:
            raise ConnectorConfigError(
                f"evidence endpoint must use https (got {parsed.scheme or 'none'})"
            )
        if parsed.username or parsed.password:
            raise ConnectorConfigError(
                "do not embed credentials in the evidence endpoint URL; "
                "pass an Authorization header from a secret store instead"
            )
        if not parsed.hostname:
            raise ConnectorConfigError("evidence endpoint URL has no host")
        if parsed.scheme == "http" and not self.allow_private:
            raise ConnectorConfigError(
                "plain http is only allowed for loopback test endpoints "
                "(set allow_private=True explicitly)"
            )
        if self.allowed_hosts and parsed.hostname.lower() not in self.allowed_hosts:
            raise ConnectorConfigError(
                f"host {parsed.hostname!r} is not in the connector allowlist "
                f"{sorted(self.allowed_hosts)}"
            )
        if not self.allow_private and _is_private_address(
            parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80)
        ):
            raise ConnectorConfigError(
                f"evidence host {parsed.hostname!r} resolves to a private or "
                "reserved address; SSRF protection refused the connection"
            )

    def collect(self, subject: str, *, as_of: str | None = None) -> Collection:
        self.validate_config()
        query = urllib.parse.urlencode({"subject": subject})
        url = f"{self.base_url}/evidence?{query}"
        request = urllib.request.Request(
            url,
            method="GET",
            headers={
                "Accept": "application/json",
                **self.headers,
            },
        )
        opener = urllib.request.build_opener(_NoRedirect)
        try:
            with opener.open(request, timeout=self.timeout) as response:
                status = getattr(response, "status", 200)
                if status != 200:
                    raise ConnectorError(
                        f"evidence endpoint returned HTTP {status} for {url}"
                    )
                raw = response.read(self.max_bytes + 1)
        except urllib.error.HTTPError as exc:
            raise ConnectorError(
                f"evidence endpoint returned HTTP {exc.code} for {url}"
            ) from None
        except urllib.error.URLError as exc:
            raise ConnectorError(
                f"cannot reach evidence endpoint {url}: {exc.reason}"
            ) from None
        except TimeoutError:
            raise ConnectorError(
                f"evidence endpoint timed out after {self.timeout}s: {url}"
            ) from None
        if len(raw) > self.max_bytes:
            raise ConnectorError(
                f"evidence response exceeds the {self.max_bytes} byte limit"
            )
        try:
            payload: Any = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ConnectorError(
                f"evidence endpoint did not return valid JSON: {exc}"
            ) from None
        try:
            tables, files = parse_workspace_bundle(payload)
        except WorkspaceError as exc:
            raise ConnectorError(
                f"evidence endpoint returned an invalid workspace bundle: {exc}"
            ) from None
        return Collection(
            tables=tables,
            files=files,
            source_type="http-json-connector",
            metadata={
                "subject": subject,
                "as_of": as_of,
                "endpoint": f"{self.base_url}/evidence",
            },
        )
