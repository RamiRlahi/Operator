"""Small real-model evaluation in temporary databases, with simulated approvals."""
import os
from pathlib import Path

from dotenv import load_dotenv
from agent.llm import OllamaLLMClient
from eval.runner import EvalRunner


def main():
    root = Path(__file__).resolve().parent.parent
    load_dotenv(root / ".env")
    client = OllamaLLMClient(model=os.getenv("OLLAMA_MODEL", "qwen3:8b"),
                             base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"))
    print(f"Real local model: {client.model}; test-harness approvals only; at most 40 requests.")
    runner = EvalRunner(root / "eval" / "results" / "local",
                        scenario_ids={"SCN-001", "SCN-018", "SCN-026", "SCN-029"})
    report = runner.run_all(client)
    return 0 if all(row["passed"] for row in report["scenario_results"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
