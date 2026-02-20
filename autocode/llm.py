"""
LLM client abstraction for AutoCode.
Supports OpenAI, Anthropic (Claude), and mock provider for testing.
"""

import os
from abc import ABC, abstractmethod
from typing import Optional

import yaml


def load_config(config_path: Optional[str] = None) -> dict:
    """Load config from YAML. Default: autocode/config.yaml."""
    if config_path is None:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        config_path = os.path.join(base, "config.yaml")
    with open(config_path) as f:
        return yaml.safe_load(f)


class BaseLLM(ABC):
    """Abstract LLM interface."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        *,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        system: Optional[str] = None,
    ) -> str:
        """Return generated text."""
        pass


class OpenAIClient(BaseLLM):
    """OpenAI API client (GPT-4o, etc.)."""

    def __init__(self, model: Optional[str] = None, api_key: Optional[str] = None):
        cfg = load_config()
        llm_cfg = cfg.get("llm", {})
        self.model = model or llm_cfg.get("model", "gpt-4o")
        key_env = llm_cfg.get("api_key_env", "OPENAI_API_KEY")
        self.api_key = api_key or os.environ.get(key_env)
        if not self.api_key:
            raise ValueError(f"Set {key_env} or pass api_key")

    def generate(
        self,
        prompt: str,
        *,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        system: Optional[str] = None,
    ) -> str:
        try:
            from openai import OpenAI
        except ImportError:
            raise ImportError("Install openai: pip install openai")
        client = OpenAI(api_key=self.api_key)
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        resp = client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return (resp.choices[0].message.content or "").strip()


class AnthropicClient(BaseLLM):
    """Anthropic API client (Claude)."""

    def __init__(self, model: Optional[str] = None, api_key: Optional[str] = None):
        cfg = load_config()
        llm_cfg = cfg.get("llm", {})
        self.model = model or llm_cfg.get("anthropic_model", "claude-sonnet-4-20250514")
        key_env = llm_cfg.get("anthropic_api_key_env", "ANTHROPIC_API_KEY")
        self.api_key = (
            api_key
            or llm_cfg.get("anthropic_api_key")
            or os.environ.get(key_env)
        )
        if not self.api_key:
            raise ValueError(f"Set {key_env}, anthropic_api_key in config, or pass api_key")

    def generate(
        self,
        prompt: str,
        *,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        system: Optional[str] = None,
    ) -> str:
        try:
            from anthropic import Anthropic
        except ImportError:
            raise ImportError("Install anthropic: pip install anthropic")
        client = Anthropic(api_key=self.api_key)
        kwargs = {
            "model": self.model,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "messages": [{"role": "user", "content": prompt}],
        }
        if system:
            kwargs["system"] = system
        # Use streaming + get_final_message() to avoid "Streaming is required for operations
        # that may take longer than 10 minutes" on long one-call problem generation.
        with client.messages.stream(**kwargs) as stream:
            message = stream.get_final_message()
        text = message.content[0].text if message.content else ""
        return text.strip()


class MockLLM(BaseLLM):
    """Mock LLM for tests; returns placeholder or echo."""

    def __init__(self, echo: bool = False):
        self.echo = echo

    def generate(
        self,
        prompt: str,
        *,
        max_tokens: int = 4096,
        temperature: float = 0.7,
        system: Optional[str] = None,
    ) -> str:
        if self.echo:
            return prompt[:max_tokens]
        return "MOCK_RESPONSE"


def get_llm(provider: Optional[str] = None) -> BaseLLM:
    """Factory: load config and return LLM instance."""
    cfg = load_config()
    llm_cfg = cfg.get("llm", {})
    prov = provider or llm_cfg.get("provider", "openai")
    if prov == "mock":
        return MockLLM()
    if prov == "openai":
        return OpenAIClient()
    if prov == "anthropic":
        return AnthropicClient()
    raise ValueError(f"Unknown LLM provider: {prov}. Use: openai, anthropic, mock")
