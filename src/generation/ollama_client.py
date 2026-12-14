
# ollama_client.py

import logging
import time
from typing import Optional

import httpx

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for communicating with a local Ollama instance."""

    def __init__(
        self,
        model_name: str = "llama3.2:1b",
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 180.0,
        num_ctx: int = 4096,
        temperature: float = 0.1,
        num_predict: int = 1024,
    ):
        self.model_name = model_name
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.num_ctx = num_ctx
        self.temperature = temperature
        self.num_predict = num_predict

        logger.info(
            "Ollama client initialised. Model: %s | Endpoint: %s",
            model_name, self.base_url,
        )

    def health_check(self) -> bool:
        """Check whether the local Ollama service is available."""

        try:
            response = httpx.get(
                f"{self.base_url}/api/tags",
                timeout=10.0,
            )
            response.raise_for_status()
            return True

        except httpx.HTTPError as exc:
            logger.error("Ollama health check failed: %s", exc)
            return False

    def chat(
        self,
        messages: list[dict],
        options: Optional[dict] = None,
    ) -> dict:
        """Send chat messages and return the generated response."""

        if not messages:
            raise ValueError("Messages cannot be empty.")

        payload = {
            "model": self.model_name,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_ctx": self.num_ctx,
                "num_predict": self.num_predict,
            },
        }

        # Allow callers to override generation settings.
        if options:
            payload["options"].update(options)

        start_time = time.perf_counter()

        try:
            response = httpx.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()

            result = response.json()
            content = result.get("message", {}).get("content", "")

            if not content.strip():
                raise RuntimeError("Ollama returned an empty response.")

            elapsed_ms = (time.perf_counter() - start_time) * 1000

            logger.info(
                "LLM generation completed. Model: %s | Duration: %.2f ms",
                self.model_name, elapsed_ms,
            )

            return {
                "content": content,
                "model": result.get("model", self.model_name),
                "duration_ms": round(elapsed_ms, 2),
                "prompt_tokens": result.get("prompt_eval_count", 0),
                "completion_tokens": result.get("eval_count", 0),
            }

        except httpx.HTTPError as exc:
            logger.exception("Ollama communication failed.")
            raise RuntimeError(f"Unable to communicate with Ollama: {exc}") from exc