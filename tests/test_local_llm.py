import json
from unittest.mock import Mock, MagicMock
import pytest
from agent.llm import OllamaLLMClient


def test_local_transport_uses_bounded_real_generation(monkeypatch):
    monkeypatch.delenv("OLLAMA_NUM_GPU", raising=False)
    response = Mock()
    response.read.return_value = json.dumps({"done": True, "message": {"content": "OK"},
                                            "prompt_eval_count": 21, "eval_count": 2}).encode()
    opener = MagicMock()
    opener.open.return_value.__enter__.return_value = response
    monkeypatch.setattr("urllib.request.build_opener", Mock(return_value=opener))
    assert OllamaLLMClient().complete([{"role": "user", "content": "test"}]) == ("OK", 21, 2, 0.0)
    request = opener.open.call_args.args[0]
    body = json.loads(request.data)
    assert body["options"]["num_predict"] == 500
    assert "num_gpu" not in body["options"]
    assert body["stream"] is False and body["think"] is False
    assert request.get_header("Authorization") is None
    assert request.full_url == "http://127.0.0.1:11434/api/chat"


def test_local_transport_can_force_cpu_when_gpu_inference_fails(monkeypatch):
    response = Mock()
    response.read.return_value = json.dumps({"done": True, "message": {"content": "OK"}}).encode()
    opener = MagicMock()
    opener.open.return_value.__enter__.return_value = response
    monkeypatch.setattr("urllib.request.build_opener", Mock(return_value=opener))
    monkeypatch.setenv("OLLAMA_NUM_GPU", "0")

    OllamaLLMClient().complete([{"role": "user", "content": "test"}])

    body = json.loads(opener.open.call_args.args[0].data)
    assert body["options"]["num_gpu"] == 0


@pytest.mark.parametrize("value", ["not-a-number", "-2"])
def test_local_client_rejects_invalid_gpu_override(monkeypatch, value):
    monkeypatch.setenv("OLLAMA_NUM_GPU", value)

    with pytest.raises(ValueError, match="OLLAMA_NUM_GPU"):
        OllamaLLMClient()


def test_local_transport_does_not_retry(monkeypatch):
    opener = Mock()
    opener.open.side_effect = TimeoutError
    monkeypatch.setattr("urllib.request.build_opener", Mock(return_value=opener))
    with pytest.raises(TimeoutError):
        OllamaLLMClient().complete([])
    assert opener.open.call_count == 1


@pytest.mark.parametrize("url", ["https://example.com", "http://example.com", "http://key@localhost:11434"])
def test_local_client_rejects_external_or_credential_urls(url):
    with pytest.raises(ValueError):
        OllamaLLMClient(base_url=url)
