from kintaiyi.openai_compatible_client import OpenAICompatibleClient, TokenQuotaExceededError

__all__ = ["DEFAULT_MODEL", "OpenAIClient", "TokenQuotaExceededError"]

# Default model to use across all functions
DEFAULT_MODEL = "gpt-4o-mini"


class OpenAIClient(OpenAICompatibleClient):
    """Standard OpenAI endpoint; kept as a compatibility wrapper."""

    provider_name = "OpenAI"

    def __init__(self, api_key):
        super().__init__(api_key=api_key, base_url=None)

    def get_chat_completion(self, messages, model=DEFAULT_MODEL, **kwargs):
        return super().get_chat_completion(messages=messages, model=model, **kwargs)
