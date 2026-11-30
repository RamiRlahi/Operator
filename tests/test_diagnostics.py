import json
import sys
from io import BytesIO
from unittest.mock import Mock
from urllib.error import URLError

import pytest

from agent.diagnostics import diagnose_mode


def set_cloud_configuration(monkeypatch):
    values = {
        "BLOOMI_API_KEY": "test-key-not-real",
        "BLOOMI_BASE_URL": "https://api.example.invalid/v1",
        "BLOOMI_MODEL": "test-model",
        "BLOOMI_INPUT_USD_PER_MILLION": "1.5",
        "BLOOMI_OUTPUT_USD_PER_MILLION": "2.5",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)
    return values


def set_ollama_response(monkeypatch, body):
    opener = Mock()
    opener.open.return_value = BytesIO(body)
    monkeypatch.setattr("agent.diagnostics.build_opener", Mock(return_value=opener))
    return opener


def set_local_configuration(monkeypatch, model="qwen3:8b", base_url="http://127.0.0.1:11434"):
    monkeypatch.setenv("OLLAMA_MODEL", model)
    monkeypatch.setenv("OLLAMA_BASE_URL", base_url)
    monkeypatch.setenv("MAX_OUTPUT_TOKENS", "500")
    monkeypatch.delenv("OLLAMA_NUM_GPU", raising=False)


def test_local_diagnostics_verify_server_and_configured_model(monkeypatch):
    set_local_configuration(monkeypatch)
    opener = set_ollama_response(
        monkeypatch, b'{"models":[{"name":"qwen3:8b"},{"name":"other-model"}]}')

    report = diagnose_mode("local")

    assert report["status"] == "ready"
    assert [check["status"] for check in report["checks"]] == ["ok", "ok"]
    request = opener.open.call_args.args[0]
    assert request.full_url == "http://127.0.0.1:11434/api/tags"
    assert opener.open.call_args.kwargs["timeout"] == 3


def test_local_diagnostics_recommend_pull_when_model_is_missing(monkeypatch):
    set_local_configuration(monkeypatch)
    set_ollama_response(monkeypatch, b'{"models":[{"name":"other-model"}]}')

    report = diagnose_mode("local")

    assert report["status"] == "needs_attention"
    assert "ollama pull <model>" in report["checks"][1]["message"]


def test_local_diagnostics_give_actionable_message_when_server_is_unavailable(monkeypatch):
    set_local_configuration(monkeypatch)
    opener = Mock()
    opener.open.side_effect = URLError("connection refused")
    monkeypatch.setattr("agent.diagnostics.build_opener", Mock(return_value=opener))

    report = diagnose_mode("local")

    assert report["status"] == "needs_attention"
    assert "Start Ollama" in report["checks"][0]["message"]
    assert "connection refused" not in json.dumps(report)


def test_local_diagnostics_reject_invalid_settings_before_network(monkeypatch):
    set_local_configuration(monkeypatch, base_url="https://remote.example")
    opener = Mock()
    monkeypatch.setattr("agent.diagnostics.build_opener", opener)

    report = diagnose_mode("local")

    assert report["status"] == "needs_attention"
    assert report["checks"][0]["name"] == "Local model settings"
    opener.assert_not_called()


def test_local_diagnostics_explain_invalid_gpu_override(monkeypatch):
    set_local_configuration(monkeypatch)
    monkeypatch.setenv("OLLAMA_NUM_GPU", "cpu")
    opener = Mock()
    monkeypatch.setattr("agent.diagnostics.build_opener", opener)

    report = diagnose_mode("local")

    assert report["status"] == "needs_attention"
    assert "OLLAMA_NUM_GPU" in report["checks"][0]["message"]
    opener.assert_not_called()


def test_cloud_diagnostics_validate_settings_without_exposing_credentials(monkeypatch):
    config = set_cloud_configuration(monkeypatch)

    report = diagnose_mode("cloud")

    assert report["status"] == "ready"
    assert report["checks"][0]["status"] == "ok"
    assert report["checks"][1]["status"] == "info"
    assert "Not tested" in report["checks"][1]["message"]
    assert config["BLOOMI_API_KEY"] not in json.dumps(report)


@pytest.mark.parametrize(("name", "value", "message"), [
    ("BLOOMI_BASE_URL", "http://api.example.invalid/v1", "HTTPS"),
    ("BLOOMI_OUTPUT_USD_PER_MILLION", "NaN", "USD rates"),
])
def test_cloud_diagnostics_report_invalid_configuration(monkeypatch, name, value, message):
    set_cloud_configuration(monkeypatch)
    monkeypatch.setenv(name, value)

    report = diagnose_mode("cloud")

    assert report["status"] == "needs_attention"
    assert message in report["checks"][0]["message"]


def test_mock_diagnostics_are_offline_and_ready():
    report = diagnose_mode("mock")

    assert report["status"] == "ready"
    assert report["checks"][0]["status"] == "ok"


def test_cli_exposes_mock_diagnostics(monkeypatch, capsys):
    import main

    monkeypatch.setattr(sys, "argv", ["main.py", "--diagnose", "mock"])

    assert main.main() == 0
    assert "Diagnostics for mock mode: ready" in capsys.readouterr().out
