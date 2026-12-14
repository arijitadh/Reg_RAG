
# test_ollama_client.py

import pytest
import httpx

from src.generation.ollama_client import OllamaClient


def test_client_initialisation():

    client = OllamaClient()

    assert client.model_name == "llama3.2:1b"
    assert client.num_ctx == 4096
    assert client.temperature == 0.1


def test_empty_messages():

    client = OllamaClient()

    with pytest.raises(ValueError):
        client.chat([])


def test_health_check(monkeypatch):

    client = OllamaClient()

    def mock_get(*args, **kwargs):
        return httpx.Response(
            200,
            json={"models": []},
            request=httpx.Request(
                "GET", "http://127.0.0.1:11434/api/tags"
            ),
        )

    monkeypatch.setattr(httpx, "get", mock_get)

    assert client.health_check() is True


def test_chat_response(monkeypatch):

    client = OllamaClient()

    mock_result = {
        "model": "llama3.2:1b",
        "message": {"content": "The Board oversees credit risk management."},
        "prompt_eval_count": 100,
        "eval_count": 20,
    }

    def mock_post(*args, **kwargs):
        return httpx.Response(
            200,
            json=mock_result,
            request=httpx.Request(
                "POST", "http://127.0.0.1:11434/api/chat"
            ),
        )

    monkeypatch.setattr(httpx, "post", mock_post)

    result = client.chat([
        {"role": "user", "content": "Explain credit risk management."}
    ])

    assert result["content"] == "The Board oversees credit risk management."
    assert result["model"] == "llama3.2:1b"
    assert result["prompt_tokens"] == 100
    assert result["completion_tokens"] == 20


def test_custom_generation_options(monkeypatch):

    client = OllamaClient()
    captured = {}

    def mock_post(*args, **kwargs):
        captured.update(kwargs["json"])

        return httpx.Response(
            200,
            json={
                "model": "llama3.2:1b",
                "message": {"content": "Test response."},
            },
            request=httpx.Request(
                "POST", "http://127.0.0.1:11434/api/chat"
            ),
        )

    monkeypatch.setattr(httpx, "post", mock_post)

    client.chat(
        [{"role": "user", "content": "Test"}],
        options={"temperature": 0.2},
    )

    assert captured["options"]["temperature"] == 0.2
    assert captured["options"]["num_ctx"] == 4096# PowerShell

