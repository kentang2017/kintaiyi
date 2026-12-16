import httpx
import openai
import pytest

from kintaiyi import ai_net
from kintaiyi.ai_net import UnsafeEndpointError, backoff_delay, validate_base_url
from kintaiyi.openai_compatible_client import OpenAICompatibleClient, TokenQuotaExceededError

REQUEST = httpx.Request("POST", "https://api.example.com/v1/chat/completions")


def _status_error(cls, status: int, message: str = "error"):
    return cls(message, response=httpx.Response(status, request=REQUEST), body=None)


def _resolve_to(monkeypatch, ip: str) -> None:
    family = 10 if ":" in ip else 2
    infos = [(family, 1, 6, "", (ip, 443))]
    monkeypatch.setattr(ai_net.socket, "getaddrinfo", lambda *a, **k: infos)


@pytest.mark.parametrize(
    "url, resolved_ip",
    [
        ("http://api.example.com/v1", "93.184.216.34"),
        ("https://10.0.0.5/v1", None),
        ("https://169.254.169.254/latest", None),
        ("https://127.0.0.1:8000/v1", None),
        ("https://api.example.com/v1", "192.168.1.10"),
        ("https://user:pw@api.example.com/v1", "93.184.216.34"),
    ],
)
def test_validate_base_url_rejects_unsafe_endpoints(monkeypatch, url, resolved_ip):
    monkeypatch.delenv(ai_net.ALLOW_PRIVATE_ENV, raising=False)
    if resolved_ip:
        _resolve_to(monkeypatch, resolved_ip)
    with pytest.raises(UnsafeEndpointError):
        validate_base_url(url)


def test_validate_base_url_accepts_public_https(monkeypatch):
    monkeypatch.delenv(ai_net.ALLOW_PRIVATE_ENV, raising=False)
    _resolve_to(monkeypatch, "93.184.216.34")
    assert validate_base_url("https://api.example.com/v1") == "https://api.example.com/v1"


def test_private_access_opt_in_allows_local_endpoint(monkeypatch):
    monkeypatch.setenv(ai_net.ALLOW_PRIVATE_ENV, "1")
    assert validate_base_url("http://localhost:8000/v1") == "http://localhost:8000/v1"


def test_client_rejects_private_base_url_at_construction(monkeypatch):
    monkeypatch.delenv(ai_net.ALLOW_PRIVATE_ENV, raising=False)
    with pytest.raises(UnsafeEndpointError):
        OpenAICompatibleClient(api_key="k", base_url="https://10.0.0.5/v1")


def test_auth_error_is_not_retried(monkeypatch):
    monkeypatch.setattr(ai_net.time, "sleep", lambda _s: None)
    client = OpenAICompatibleClient(api_key="k")
    calls = []

    def fn():
        calls.append(1)
        raise _status_error(openai.AuthenticationError, 401)

    with pytest.raises(openai.AuthenticationError):
        client._call_with_retry(fn)
    assert len(calls) == 1


def test_rate_limit_burst_is_retried_then_succeeds(monkeypatch):
    monkeypatch.setattr(ai_net.time, "sleep", lambda _s: None)
    client = OpenAICompatibleClient(api_key="k")
    outcomes = [_status_error(openai.RateLimitError, 429, "rate limited"), "ok"]

    def fn():
        item = outcomes.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    assert client._call_with_retry(fn) == "ok"


def test_quota_exhaustion_raises_immediately(monkeypatch):
    monkeypatch.setattr(ai_net.time, "sleep", lambda _s: None)
    client = OpenAICompatibleClient(api_key="k")
    calls = []

    def fn():
        calls.append(1)
        raise _status_error(openai.RateLimitError, 429, "insufficient_quota")

    with pytest.raises(TokenQuotaExceededError):
        client._call_with_retry(fn)
    assert len(calls) == 1


def test_server_errors_stop_after_max_retries(monkeypatch):
    monkeypatch.setattr(ai_net.time, "sleep", lambda _s: None)
    client = OpenAICompatibleClient(api_key="k")
    calls = []

    def fn():
        calls.append(1)
        raise _status_error(openai.InternalServerError, 500)

    with pytest.raises(openai.InternalServerError):
        client._call_with_retry(fn)
    assert len(calls) == ai_net.MAX_RETRIES


def test_backoff_respects_retry_after_and_cap():
    assert backoff_delay(1, retry_after=20) >= 20
    assert backoff_delay(10) <= ai_net.MAX_DELAY_SECONDS
