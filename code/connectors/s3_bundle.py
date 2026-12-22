"""S3-compatible bucket connector (AWS SigV4, no SDK dependency).

The bucket holds the same workspace bundle JSON used by the other intake paths:

    s3://<bucket>/<prefix>workspace.json

Configuration comes from constructor arguments or the environment (never from
the bundle): ``OSTRYN_S3_BUCKET``, ``OSTRYN_S3_PREFIX`` (default ``""``),
``OSTRYN_S3_REGION``, ``OSTRYN_S3_ENDPOINT`` (optional, for S3-compatible
stores such as MinIO), ``OSTRYN_S3_ACCESS_KEY_ID`` and
``OSTRYN_S3_SECRET_ACCESS_KEY`` (plus optional ``OSTRYN_S3_SESSION_TOKEN``).

Security boundaries: https-only endpoints (plain http only for loopback test
servers with explicit ``allow_private=True``), response-size cap, timeout,
no redirects, and credentials read from configuration/environment only.
"""

from __future__ import annotations

import datetime
import hashlib
import hmac
import ipaddress
import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from connectors.base import Collection, Connector, ConnectorConfigError, ConnectorError
from workspace import WorkspaceError, parse_workspace_bundle

MAX_OBJECT_BYTES = 2 * 1024 * 1024
DEFAULT_TIMEOUT = 15.0
BUCKET_RE = re.compile(r"^[a-z0-9][a-z0-9.\-]{2,62}$")
KEY_RE = re.compile(r"^[A-Za-z0-9!_.*'()\-/]+$")


def _hmac_sha256(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _signing_key(secret: str, datestamp: str, region: str, service: str) -> bytes:
    k = _hmac_sha256(f"AWS4{secret}".encode("utf-8"), datestamp)
    k = _hmac_sha256(k, region)
    k = _hmac_sha256(k, service)
    return _hmac_sha256(k, "aws4_request")


def sign_request(
    *,
    method: str,
    url: str,
    payload: bytes = b"",
    access_key: str,
    secret_key: str,
    region: str,
    service: str = "s3",
    amz_date: str | None = None,
    session_token: str | None = None,
) -> dict[str, str]:
    """Return signed headers for an AWS SigV4 request (stdlib only)."""
    parsed = urllib.parse.urlparse(url)
    now = amz_date or datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ"
    )
    datestamp = now[:8]
    payload_hash = _sha256_hex(payload)
    headers = {
        "host": parsed.netloc,
        "x-amz-content-sha256": payload_hash,
        "x-amz-date": now,
    }
    if session_token:
        headers["x-amz-security-token"] = session_token
    canonical_headers = "".join(
        f"{name}:{headers[name].strip()}\n" for name in sorted(headers)
    )
    signed_headers = ";".join(sorted(headers))
    canonical_query = "&".join(
        f"{k}={urllib.parse.quote(v, safe='')}"
        for k, v in sorted(urllib.parse.parse_qsl(parsed.query, keep_blank_values=True))
    )
    canonical_request = "\n".join(
        [
            method,
            urllib.parse.quote(parsed.path or "/", safe="/-_.~"),
            canonical_query,
            canonical_headers,
            signed_headers,
            payload_hash,
        ]
    )
    scope = f"{datestamp}/{region}/{service}/aws4_request"
    string_to_sign = "\n".join(
        [
            "AWS4-HMAC-SHA256",
            now,
            scope,
            _sha256_hex(canonical_request.encode("utf-8")),
        ]
    )
    signature = hmac.new(
        _signing_key(secret_key, datestamp, region, service),
        string_to_sign.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    authorization = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    out = dict(headers)
    out["Authorization"] = authorization
    return out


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
        ip = ipaddress.ip_address(info[4][0])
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


class S3BundleConnector(Connector):
    name = "s3-bundle"
    supports_remediation = False

    def __init__(
        self,
        *,
        bucket: str | None = None,
        prefix: str | None = None,
        region: str | None = None,
        endpoint: str | None = None,
        access_key_id: str | None = None,
        secret_access_key: str | None = None,
        session_token: str | None = None,
        object_key: str = "workspace.json",
        allow_private: bool = False,
        timeout: float = DEFAULT_TIMEOUT,
        max_bytes: int = MAX_OBJECT_BYTES,
    ) -> None:
        import os

        self.bucket = (bucket or os.environ.get("OSTRYN_S3_BUCKET") or "").strip()
        prefix = (
            prefix if prefix is not None else os.environ.get("OSTRYN_S3_PREFIX", "")
        ).strip("/")
        self.prefix = f"{prefix}/" if prefix else ""
        self.region = (region or os.environ.get("OSTRYN_S3_REGION") or "").strip()
        self.endpoint = (
            (endpoint or os.environ.get("OSTRYN_S3_ENDPOINT") or "").strip().rstrip("/")
        )
        self.access_key_id = (
            access_key_id or os.environ.get("OSTRYN_S3_ACCESS_KEY_ID") or ""
        ).strip()
        self.secret_access_key = (
            secret_access_key or os.environ.get("OSTRYN_S3_SECRET_ACCESS_KEY") or ""
        ).strip()
        self.session_token = (
            session_token or os.environ.get("OSTRYN_S3_SESSION_TOKEN") or ""
        ).strip()
        self.object_key = (self.prefix + object_key).lstrip("/")
        self.allow_private = allow_private
        self.timeout = timeout
        self.max_bytes = max_bytes

    # ---- config --------------------------------------------------------

    def validate_config(self) -> None:
        if not self.bucket:
            raise ConnectorConfigError(
                "OSTRYN_S3_BUCKET is required (the bucket holding workspace.json)"
            )
        if not BUCKET_RE.match(self.bucket):
            raise ConnectorConfigError(f"invalid S3 bucket name: {self.bucket!r}")
        if not KEY_RE.match(self.object_key):
            raise ConnectorConfigError(f"invalid S3 object key: {self.object_key!r}")
        if not self.region:
            raise ConnectorConfigError("OSTRYN_S3_REGION is required, e.g. us-east-1")
        if not self.access_key_id or not self.secret_access_key:
            raise ConnectorConfigError(
                "S3 credentials are required: set OSTRYN_S3_ACCESS_KEY_ID and "
                "OSTRYN_S3_SECRET_ACCESS_KEY (use a session token for scoped access)"
            )
        if self.endpoint:
            parsed = urllib.parse.urlparse(self.endpoint)
            if parsed.scheme not in {"https", "http"}:
                raise ConnectorConfigError(
                    f"S3 endpoint must use https (got {parsed.scheme or 'none'})"
                )
            if not parsed.hostname:
                raise ConnectorConfigError("S3 endpoint URL has no host")
            if parsed.scheme == "http" and not self.allow_private:
                raise ConnectorConfigError(
                    "plain-http S3 endpoints are only allowed for loopback test "
                    "servers (set allow_private=True explicitly)"
                )
            if not self.allow_private and _is_private_address(
                parsed.hostname, parsed.port or 80
            ):
                raise ConnectorConfigError(
                    f"S3 endpoint host {parsed.hostname!r} resolves to a private "
                    "or reserved address; SSRF protection refused the connection"
                )

    def _object_url(self) -> str:
        key = urllib.parse.quote(self.object_key, safe="/-_.~")
        if self.endpoint:
            return f"{self.endpoint}/{self.bucket}/{key}"
        host = (
            f"{self.bucket}.s3.{self.region}.amazonaws.com"
            if self.region != "us-east-1"
            else f"{self.bucket}.s3.amazonaws.com"
        )
        return f"https://{host}/{key}"

    # ---- collection ----------------------------------------------------

    def _fetch(self) -> bytes:
        self.validate_config()
        url = self._object_url()
        headers = sign_request(
            method="GET",
            url=url,
            payload=b"",
            access_key=self.access_key_id,
            secret_key=self.secret_access_key,
            region=self.region,
            session_token=self.session_token or None,
        )
        request = urllib.request.Request(
            url,
            method="GET",
            headers={**headers, "Accept": "application/json"},
        )
        opener = urllib.request.build_opener(_NoRedirect)
        try:
            with opener.open(request, timeout=self.timeout) as response:
                status = getattr(response, "status", 200)
                if status != 200:
                    raise ConnectorError(f"S3 returned HTTP {status} for {url}")
                raw = response.read(self.max_bytes + 1)
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read(400).decode("utf-8", "replace")
            except Exception:  # noqa: BLE001 - best-effort error context
                pass
            raise ConnectorError(
                f"S3 returned HTTP {exc.code} for {url}{': ' + detail if detail else ''}"
            ) from None
        except urllib.error.URLError as exc:
            raise ConnectorError(
                f"cannot reach S3 endpoint {url}: {exc.reason}"
            ) from None
        except TimeoutError:
            raise ConnectorError(
                f"S3 request timed out after {self.timeout}s: {url}"
            ) from None
        if len(raw) > self.max_bytes:
            raise ConnectorError(
                f"workspace object exceeds the {self.max_bytes} byte limit"
            )
        return raw

    def collect(self, subject: str, *, as_of: str | None = None) -> Collection:
        raw = self._fetch()
        try:
            payload: Any = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ConnectorError(f"workspace object is not valid JSON: {exc}") from None
        try:
            tables, files = parse_workspace_bundle(payload)
        except WorkspaceError as exc:
            raise ConnectorError(
                f"workspace object is not a valid workspace bundle: {exc}"
            ) from None
        return Collection(
            tables=tables,
            files=files,
            source_type="s3-bundle-connector",
            metadata={
                "subject": subject,
                "as_of": as_of,
                "bucket": self.bucket,
                "object_key": self.object_key,
                "endpoint": self.endpoint or "aws",
            },
        )
