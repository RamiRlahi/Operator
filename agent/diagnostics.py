"""Provider setup checks that avoid sending completion requests."""

import json
import math
import os
from typing import Any, Mapping
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

from agent.llm import OllamaLLMClient


def load_cloud_configuration(environ: Mapping[str, str] | None = None) -> dict[str, Any]:
    env = os.environ if environ is None else environ
    api_key = env.get("BLOOMI_API_KEY", "").strip()
    base_url = env.get("BLOOMI_BASE_URL", "").strip()
    model = env.get("BLOOMI_MODEL", "").strip()
    if not all((api_key, base_url, model)) or api_key.startswith("your_"):
        raise ValueError("--live requires BLOOMI_API_KEY, BLOOMI_BASE_URL and BLOOMI_MODEL in your local .env.")

    from urllib.parse import urlparse

    if urlparse(base_url).scheme != "https" or not urlparse(base_url).hostname:
        raise ValueError("BLOOMI_BASE_URL must be an HTTPS API base URL.")

    try:
        input_rate = float(env["BLOOMI_INPUT_USD_PER_MILLION"])
        output_rate = float(env["BLOOMI_OUTPUT_USD_PER_MILLION"])
        if not all(math.isfinite(rate) and rate >= 0 for rate in (input_rate, output_rate)):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        raise ValueError("Set the verified Bloomi input and output USD rates per million tokens before running live.")

    return {
        "api_key": api_key,
        "base_url": base_url,
        "model": model,
        "input_rate": input_rate,
        "output_rate": output_rate,
    }


def _report(mode: str, checks: list[dict[str, str]]) -> dict[str, Any]:
    status = "needs_attention" if any(check["status"] == "error" for check in checks) else "ready"
    return {"mode": mode, "status": status, "checks": checks}


def _diagnose_local() -> dict[str, Any]:
    model = os.getenv("OLLAMA_MODEL", "qwen3:8b")
    base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    try:
        max_tokens = int(os.getenv("MAX_OUTPUT_TOKENS", "500"))
        client = OllamaLLMClient(model=model, base_url=base_url, max_tokens=max_tokens)
    except (TypeError, ValueError):
        return _report("local", [{
            "name": "Local model settings",
            "status": "error",
            "message": "Check OLLAMA_MODEL, OLLAMA_BASE_URL, MAX_OUTPUT_TOKENS (1-1000), and OLLAMA_NUM_GPU (-1 or 0+).",
        }])

    request = Request(client.base_url + "/api/tags")
    try:
        with build_opener(ProxyHandler({})).open(request, timeout=3) as response:
            payload = json.load(response)
    except (OSError, TimeoutError, URLError):
        return _report("local", [{
            "name": "Ollama server",
            "status": "error",
            "message": "Ollama did not respond locally. Start Ollama and run this check again.",
        }])
    except (json.JSONDecodeError, UnicodeDecodeError):
        return _report("local", [{
            "name": "Ollama server",
            "status": "error",
            "message": "Ollama returned an unreadable model-list response. Check that Ollama is up to date.",
        }])

    models = payload.get("models") if isinstance(payload, dict) else None
    if not isinstance(models, list):
        return _report("local", [{
            "name": "Ollama server",
            "status": "error",
            "message": "Ollama returned an unexpected model-list response.",
        }])

    installed = {
        item.get("name")
        for item in models
        if isinstance(item, dict) and isinstance(item.get("name"), str)
    }
    checks = [{
        "name": "Ollama server",
        "status": "ok",
        "message": "Ollama responded to its local health check.",
    }]
    if client.model not in installed:
        checks.append({
            "name": "Configured model",
            "status": "error",
            "message": "The configured model is not installed. Run 'ollama pull <model>' for OLLAMA_MODEL.",
        })
    else:
        checks.append({
            "name": "Configured model",
            "status": "ok",
            "message": "The configured model is installed.",
        })
    return _report("local", checks)


def diagnose_mode(mode: str) -> dict[str, Any]:
    """Check selected provider setup without making a model completion request."""
    if mode == "local":
        return _diagnose_local()
    if mode == "cloud":
        try:
            load_cloud_configuration()
        except ValueError as exc:
            return _report("cloud", [{
                "name": "Cloud configuration",
                "status": "error",
                "message": str(exc),
            }])
        return _report("cloud", [
            {
                "name": "Cloud configuration",
                "status": "ok",
                "message": "Required credentials, HTTPS endpoint, model, and rates are configured.",
            },
            {
                "name": "Provider connectivity",
                "status": "info",
                "message": "Not tested. Use --live --probe to send one connectivity request.",
            },
        ])
    if mode == "mock":
        return _report("mock", [{
            "name": "Offline demo",
            "status": "ok",
            "message": "The scripted mock is ready and does not require a model or network access.",
        }])
    raise ValueError("Unknown model mode.")
