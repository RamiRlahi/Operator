import json
from unittest.mock import Mock, MagicMock
import pytest
from agent.llm import OllamaLLMClient


def test_local_transport_uses_bounded_real_generation(monkeypatch):
    response = Mock()
    response.read.return_value = json.dumps({"done": True, "message": {"content": "OK"},
                                            "prompt_eval_count": 21, "eval_count": 2}).encode()
    opener = MagicMock()
    opener.open.return_value.__enter__.return_value = response
    monkeypatch.setattr("urllib.request.build_opener", lambda *args: opener)
    assert OllamaLLMClient().complete([{"role": "user", "content": "test"}]) == ("OK", 21, 2, 0.0)
    request = opener.open.call_args.args[0]
    body = json.loads(request.data)
    assert body["options"]["num_predict"] == 500
    assert body["stream"] is False and body["think"] is False
    assert request.get_header("Authorization") is None
    assert request.full_url == "http://127.0.0.1:11434/api/chat"


def test_local_transport_does_not_retry(monkeypatch):
    opener = Mock()
    opener.open.side_effect = TimeoutError
    monkeypatch.setattr("urllib.request.build_opener", lambda *args: opener)
    with pytest.raises(TimeoutError):
        OllamaLLMClient().complete([])
    assert opener.open.call_count == 1


@pytest.mark.parametrize("url", ["https://example.com", "http://example.com", "http://key@localhost:11434"])
def test_local_client_rejects_external_or_credential_urls(url):
    with pytest.raises(ValueError):
        OllamaLLMClient(base_url=url)
