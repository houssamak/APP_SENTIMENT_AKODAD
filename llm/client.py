"""Client LLM unique : Ollama en local ou toute API compatible OpenAI.

La cible est choisie par .env :
    LLM_BASE_URL=http://localhost:11434/v1   LLM_API_KEY=ollama   LLM_MODEL=qwen2.5:3b
ou  LLM_BASE_URL=https://api.openai.com/v1  LLM_API_KEY=sk-...   LLM_MODEL=gpt-4o-mini
"""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Literal, TypedDict

from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionSystemMessageParam, ChatCompletionUserMessageParam

load_dotenv()  # lit .env s'il existe ; ne remplace pas les variables déjà définies


class JSONResponseFormat(TypedDict):
    type: Literal["json_object"]


@dataclass
class LLMConfig:
    base_url: str = field(default_factory=lambda: os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"))
    api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", "ollama"))
    model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "qwen2.5:3b"))
    temperature: float = field(default_factory=lambda: float(os.getenv("LLM_TEMPERATURE", "0")))
    max_tokens: int = field(default_factory=lambda: int(os.getenv("LLM_MAX_TOKENS", "512")))
    timeout: float = field(default_factory=lambda: float(os.getenv("LLM_TIMEOUT", "120")))

    @property
    def is_local(self) -> bool:
        """Vrai si la requête ne sort pas de la machine (voir section 5.5)."""
        return "localhost" in self.base_url or "127.0.0.1" in self.base_url


class LLMClient:
    """Enveloppe minimale autour du SDK openai. Une méthode : chat()."""

    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig()
        self._client = OpenAI(
            base_url=self.config.base_url,
            api_key=self.config.api_key,   # Ollama ignore la valeur mais le SDK l'exige
            timeout=self.config.timeout,
        )
        self.last_latency_s: float = 0.0
        self.last_usage: dict = {}

    def chat(self, system: str, user: str, *, json_mode: bool = False) -> str:
        """Envoie un couple (consigne système, message utilisateur) et renvoie le texte."""
        messages: list[ChatCompletionSystemMessageParam | ChatCompletionUserMessageParam] = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        t0 = time.perf_counter()
        if json_mode:
            resp = self._client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                response_format=JSONResponseFormat(type="json_object"),
            )
        else:
            resp = self._client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
            )
        self.last_latency_s = time.perf_counter() - t0
        u = resp.usage
        self.last_usage = {
            "prompt_tokens": getattr(u, "prompt_tokens", 0),
            "completion_tokens": getattr(u, "completion_tokens", 0),
        }
        return resp.choices[0].message.content or ""
