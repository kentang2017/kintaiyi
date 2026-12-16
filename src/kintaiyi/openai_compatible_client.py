from openai import OpenAI

from kintaiyi.ai_net import REQUEST_TIMEOUT_SECONDS, call_with_retry, validate_base_url


class TokenQuotaExceededError(Exception):
    """Raised when the API returns a quota/rate-limit error (HTTP 429)."""


class OpenAICompatibleClient:
    """Client for OpenAI-protocol APIs (OpenAI, xAI, DeepSeek, Qwen, custom).

    Parameters
    ----------
    api_key:
        API key for the provider.
    base_url:
        Base URL of the provider's OpenAI-compatible endpoint. Must pass
        ``ai_net.validate_base_url``. If *None*, the standard OpenAI endpoint
        is used.
    """

    provider_name = "OpenAI-compatible"

    def __init__(self, api_key: str, base_url: str | None = None):
        if not api_key:
            raise ValueError("OpenAICompatibleClient must be initialized with an API key.")
        kwargs: dict = {
            "api_key": api_key,
            "timeout": REQUEST_TIMEOUT_SECONDS,
            # Retries are handled by call_with_retry; disable the SDK's own
            "max_retries": 0,
        }
        if base_url:
            kwargs["base_url"] = validate_base_url(base_url)
        self.client = OpenAI(**kwargs)

    @staticmethod
    def _is_quota_error(exc: Exception) -> bool:
        """Return True if *exc* signals an exhausted quota (not a rate burst)."""
        msg = str(exc).lower()
        return "quota" in msg or "insufficient_quota" in msg

    def _call_with_retry(self, fn, *args, **kwargs):
        return call_with_retry(
            fn,
            *args,
            provider=self.provider_name,
            is_quota_error=self._is_quota_error,
            quota_error_cls=TokenQuotaExceededError,
            **kwargs,
        )

    def get_chat_completion(self, messages, model: str, **kwargs):
        return self._call_with_retry(
            self.client.chat.completions.create,
            messages=messages,
            model=model,
            **kwargs,
        )

    def list_models(self) -> list[str]:
        """Return a list of model IDs available at the configured endpoint."""
        response = self._call_with_retry(self.client.models.list)
        return sorted(m.id for m in response.data)
