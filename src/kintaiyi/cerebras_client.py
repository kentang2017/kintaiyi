import logging

from cerebras.cloud.sdk import Cerebras

from kintaiyi.ai_net import REQUEST_TIMEOUT_SECONDS, call_with_retry

# Default model to use across all functions
DEFAULT_MODEL = "qwen-3-235b-a22b-instruct-2507"

logger = logging.getLogger(__name__)


class TokenQuotaExceededError(Exception):
    """Raised when the Cerebras API returns a daily token-quota error (HTTP 429)."""


class CerebrasClient:
    def __init__(self, api_key):
        # This client now strictly requires an api_key to be passed by the caller.
        # The caller (cerebras_chat_main.py) is responsible for sourcing this key.
        if not api_key:
            # This should ideally be caught before calling, but as a safeguard.
            raise ValueError("CerebrasClient must be initialized with an API key.")

        # Retries are handled by call_with_retry; disable the SDK's own
        self.client = Cerebras(api_key=api_key, timeout=REQUEST_TIMEOUT_SECONDS, max_retries=0)

    @staticmethod
    def _is_quota_error(exc):
        """Return True if *exc* signals a daily token-quota limit."""
        msg = str(exc).lower()
        return "429" in msg and (
            "token" in msg or "quota" in msg or "too_many_tokens" in msg
        )

    def _call_with_retry(self, fn, *args, **kwargs):
        """Call *fn* with retry on transient errors (429 bursts, 5xx, connection).

        A daily token-quota error surfaces immediately as
        ``TokenQuotaExceededError`` so the caller can show a friendly message.
        """
        return call_with_retry(
            fn,
            *args,
            provider="Cerebras",
            is_quota_error=self._is_quota_error,
            quota_error_cls=TokenQuotaExceededError,
            **kwargs,
        )

    def get_chat_completion(self, messages, model=DEFAULT_MODEL, **kwargs):
        # messages is expected to be a list of message dicts, e.g.:
        # [{"role": "system", "content": "You are helpful"},
        #  {"role": "user", "content": "Hello!"}]
        # **kwargs will capture any other parameters like max_completion_tokens, temperature, etc.

        return self._call_with_retry(
            self.client.chat.completions.create,
            messages=messages,
            model=model,
            **kwargs,
        )

    # Text completion can be kept if desired, but chat is the focus
    def get_text_completion(self, user_message, model=DEFAULT_MODEL):
        return self._call_with_retry(
            self.client.completions.create,
            prompt=user_message,
            model=model,
            max_completion_tokens=20480,
            top_p=1,
        )
