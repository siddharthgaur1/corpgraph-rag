"""Thin LLM wrappers: every rag/* step just needs .complete(prompt) -> str."""
from __future__ import annotations

import os


class ClaudeLLM:
    def __init__(self, model: str = "claude-sonnet-5", api_key: str | None = None):
        import anthropic

        self.model = model
        self._client = anthropic.Anthropic(api_key=api_key or os.environ.get("ANTHROPIC_API_KEY"))

    def complete(self, prompt: str, max_tokens: int = 1024) -> str:
        resp = self._client.messages.create(
            model=self.model, max_tokens=max_tokens, messages=[{"role": "user", "content": prompt}]
        )
        return "".join(b.text for b in resp.content if getattr(b, "type", None) == "text")


class OllamaLLM:
    """A local model served by Ollama, so the pipeline runs without an API key."""

    def __init__(self, model: str, host: str | None = None):
        self.model = model
        self.host = (host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")).rstrip("/")

    def complete(self, prompt: str, max_tokens: int = 1024) -> str:
        import requests

        # The prompt with the examples is about 2,300 tokens; Ollama cuts what doesn't fit num_ctx.
        options = {"temperature": 0, "num_predict": max_tokens, "num_ctx": 8192}
        resp = requests.post(
            f"{self.host}/api/generate",
            json={"model": self.model, "prompt": prompt, "stream": False, "options": options},
            timeout=600,
        )
        resp.raise_for_status()
        return resp.json()["response"]


def default_llm():
    """The Ollama model named in OLLAMA_MODEL, or else Claude."""
    model = os.environ.get("OLLAMA_MODEL")
    return OllamaLLM(model) if model else ClaudeLLM()
