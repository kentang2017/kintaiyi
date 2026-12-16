"""Shared networking policy for AI provider clients.

Covers endpoint validation (HTTPS only, no non-public addresses) and the
retry policy (only transient errors, capped attempts, jittered back-off).
"""

from __future__ import annotations

import ipaddress
import logging
import os
import random
import socket
import time
from collections.abc import Callable
from typing import Any, TypeVar
from urllib.parse import urlsplit

from cerebras.cloud.sdk import APIConnectionError as CerebrasConnectionError
from openai import APIConnectionError as OpenAIConnectionError

T = TypeVar("T")

# Server-side opt-in for local development only; never set from user input.
ALLOW_PRIVATE_ENV = "KINTAIYI_ALLOW_PRIVATE_AI_ENDPOINTS"

REQUEST_TIMEOUT_SECONDS = 60.0
MAX_RETRIES = 3
BASE_DELAY_SECONDS = 2.0
MAX_DELAY_SECONDS = 30.0

_CONNECTION_ERRORS = (OpenAIConnectionError, CerebrasConnectionError)

logger = logging.getLogger(__name__)


class UnsafeEndpointError(ValueError):
    """Raised when a provider base URL is not allowed by the network policy."""


def _private_access_allowed() -> bool:
    return os.getenv(ALLOW_PRIVATE_ENV, "") == "1"


def validate_base_url(url: str) -> str:
    """Return *url* if it may be used as an AI endpoint, otherwise raise.

    Only ``https`` is accepted, and every resolved address must be globally
    routable (this rejects loopback, private, link-local and cloud metadata
    addresses). Setting ``KINTAIYI_ALLOW_PRIVATE_AI_ENDPOINTS=1`` on the
    server disables these checks for local development.
    """
    parts = urlsplit(url)
    host = parts.hostname
    if not host:
        raise UnsafeEndpointError("API 地址缺少主機名。")
    if parts.username or parts.password:
        raise UnsafeEndpointError("API 地址不可包含帳號或密碼。")
    if _private_access_allowed():
        return url
    if parts.scheme != "https":
        raise UnsafeEndpointError("API 地址必須使用 https。")

    try:
        infos = socket.getaddrinfo(host, parts.port or 443, proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError) as exc:
        raise UnsafeEndpointError(f"無法解析 API 主機：{host}") from exc

    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.version == 6 and ip.ipv4_mapped is not None:
            ip = ip.ipv4_mapped
        if not ip.is_global:
            raise UnsafeEndpointError("API 地址指向非公開網絡，已拒絕。")
    return url


def is_transient_error(exc: BaseException) -> bool:
    """True for errors worth retrying: connection/timeout, 429 and 5xx."""
    if isinstance(exc, _CONNECTION_ERRORS):
        return True
    status = getattr(exc, "status_code", None)
    return isinstance(status, int) and (status == 429 or status >= 500)


def _retry_after_seconds(exc: BaseException) -> float | None:
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None)
    if headers is None:
        return None
    raw = headers.get("retry-after")
    try:
        return max(0.0, float(raw)) if raw is not None else None
    except (TypeError, ValueError):
        return None


def backoff_delay(attempt: int, retry_after: float | None = None) -> float:
    """Delay before retry number *attempt* (1-based), with jitter and a cap."""
    base = min(MAX_DELAY_SECONDS, BASE_DELAY_SECONDS * (2 ** (attempt - 1)))
    delay = base + random.uniform(0, base / 2)
    if retry_after is not None:
        delay = max(delay, retry_after)
    return min(MAX_DELAY_SECONDS, delay)


def call_with_retry(
    fn: Callable[..., T],
    *args: Any,
    provider: str,
    is_quota_error: Callable[[Exception], bool],
    quota_error_cls: type[Exception],
    **kwargs: Any,
) -> T:
    """Call *fn*, retrying only transient errors up to ``MAX_RETRIES`` times.

    Quota errors are raised immediately as *quota_error_cls*; other errors
    (e.g. 401/400) are raised on the first attempt without retrying.
    """
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:
            if is_quota_error(exc):
                raise quota_error_cls(str(exc)) from exc
            if attempt >= MAX_RETRIES or not is_transient_error(exc):
                raise
            delay = backoff_delay(attempt, _retry_after_seconds(exc))
            logger.warning(
                "%s API call failed (attempt %d/%d), retrying in %.1fs: %s",
                provider,
                attempt,
                MAX_RETRIES,
                delay,
                type(exc).__name__,
            )
            time.sleep(delay)
    raise AssertionError("unreachable")
