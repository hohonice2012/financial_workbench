import json
from collections.abc import Iterator
from typing import Any, TypeVar

from openai import OpenAI
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMClient:
    """Small reusable wrapper for AIHUB/OpenAI-compatible APIs."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        embedding_model: str | None = None,
        vision_model: str | None = None,
        timeout: float = 120.0,
    ):
        self.client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)
        self.model = model
        self.embedding_model = embedding_model
        self.vision_model = vision_model or model

    def text(self, input: str, instructions: str | None = None, max_output_tokens: int | None = None) -> str:
        messages = []
        if instructions:
            messages.append({"role": "system", "content": instructions})
        messages.append({"role": "user", "content": input})
        kwargs: dict[str, Any] = {"model": self.model, "messages": messages}
        if max_output_tokens:
            kwargs["max_tokens"] = max_output_tokens
        response = self.client.chat.completions.create(**kwargs)
        return response.choices[0].message.content or ""

    def json(self, input: str, schema: type[T], instructions: str | None = None) -> T:
        raw = self.text(input=input, instructions=instructions)
        cleaned = raw.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.strip("`")
            cleaned = cleaned.removeprefix("json").strip()
        return schema.model_validate(json.loads(cleaned))

    def stream(self, input: str, instructions: str | None = None) -> Iterator[str]:
        messages = []
        if instructions:
            messages.append({"role": "system", "content": instructions})
        messages.append({"role": "user", "content": input})
        stream = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            stream=True,
        )
        for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield delta

    def embed(self, text: str) -> list[float]:
        if not self.embedding_model:
            raise RuntimeError("Embedding model is not configured")
        response = self.client.embeddings.create(model=self.embedding_model, input=text)
        return response.data[0].embedding

    def vision(self, image_url: str, prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=self.vision_model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_url}},
                    ],
                }
            ],
        )
        return response.choices[0].message.content or ""
