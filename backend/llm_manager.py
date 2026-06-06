"""LiteLLM multi-provider LLM manager."""

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic

from config import get_settings


def get_llm(temperature: float = 0.2) -> BaseChatModel:
    settings = get_settings()

    if settings.default_llm_provider == "anthropic":
        if not settings.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required")
        return ChatAnthropic(
            model=settings.default_llm_model if "claude" in settings.default_llm_model else "claude-3-5-sonnet-20241022",
            api_key=settings.anthropic_api_key,
            temperature=temperature,
            streaming=True,
        )

    if not settings.openai_api_key:
        raise ValueError("OPENAI_API_KEY is required")

    return ChatOpenAI(
        model=settings.default_llm_model,
        api_key=settings.openai_api_key,
        temperature=temperature,
        streaming=True,
    )
