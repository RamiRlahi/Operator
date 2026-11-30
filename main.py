"""
The Operator - Main CLI Entry Point
Run interactive agent triage or trigger evaluation benchmark.

Usage:
    python main.py                      # Interactive triage of default ticket TKT-101
    python main.py --ticket TKT-102     # Interactive triage of specific ticket
    python main.py --eval               # Run the 35-scenario evaluation suite
    python main.py --reset              # Restore the demo data (the audit log is kept)
    python main.py --audit TKT-101      # Show the audit log for a ticket
"""

import argparse
import json
import math
import os
import re
from pathlib import Path

import dotenv
dotenv.load_dotenv(Path(__file__).resolve().parent / ".env")

from agent.checkpoint import HumanCheckpoint
from agent.disclosure import run_notice
from agent.diagnostics import diagnose_mode, load_cloud_configuration
from agent.llm import MockDeterministicLLMClient, OpenAILLMClient, OllamaLLMClient
from agent.loop import AgentLoop
from agent.tools import ToolRegistry
from eval.runner import EvalRunner
from sandbox.environment import SandboxEnvironment


def create_llm(use_live_api=False, use_local=False):
    if use_live_api:
        try:
            config = load_cloud_configuration()
        except ValueError as exc:
            raise SystemExit(str(exc))
        llm = OpenAILLMClient(api_key=config["api_key"], base_url=config["base_url"],
                              model=config["model"], input_rate=config["input_rate"],
                              output_rate=config["output_rate"])
        print(f"[LLM] Using live API with model {config['model']}.")
        print("[Privacy] Ticket and customer data is sent to this provider. Use fictional data only.")
    elif use_local:
        llm = OllamaLLMClient(model=os.getenv("OLLAMA_MODEL", "qwen3:8b"),
                              base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
                              max_tokens=int(os.getenv("MAX_OUTPUT_TOKENS", "500")))
        print(f"[LLM] Real local Ollama model: {llm.model}. No paid API requests.")
    else:
        print("[LLM] Using Deterministic ReAct LLM Engine.")
        llm = MockDeterministicLLMClient()

    return llm


def print_entry(entry):
    """Print one audit entry in a readable form."""
    title = " | ".join(x for x in (entry["created_at"], entry["event_type"], entry["action_type"]) if x)
    print(f"{entry['event_id']:>4}  {title}")
    for label, value in (
        ("By", entry["approver"]), ("Reason", entry["reason"]),
        ("Details", json.dumps(entry["payload"], ensure_ascii=False) if entry["payload"] else ""),
        ("Key", entry["idempotency_key"]), ("Model", entry["model"]),
        ("Prompt", entry["prompt_version"]), ("Run", entry["run_id"]),
    ):
        if value:
            print(f"      {label + ':':<9}{value}")


def show_audit(ticket_id: str):
    env = SandboxEnvironment()
    try:
        entries = env.audit_entries(ticket_id=ticket_id)
    finally:
        env.close()
    print(f"\nAUDIT LOG: {ticket_id} ({len(entries)} entries, oldest first)\n")
    for entry in entries:
        print_entry(entry)
    return 0


def run_diagnostics(mode: str) -> int:
    report = diagnose_mode(mode)
    print(f"Diagnostics for {mode} mode: {report['status'].replace('_', ' ')}")
    for check in report["checks"]:
        label = {"ok": "OK", "error": "ACTION NEEDED", "info": "INFO"}[check["status"]]
        print(f"[{label}] {check['name']}: {check['message']}")
    return 0 if report["status"] == "ready" else 1


def run_interactive(ticket_id: str, use_live_api: bool = False, trace_path: Path | None = None,
                    use_local: bool = False, probe: bool = False, approver: str = ""):
    print("\n" + "=" * 65)
    print(f"       STARTING THE OPERATOR (Target: {ticket_id})")
    print("=" * 65)

    llm = create_llm(use_live_api, use_local)

    if probe:
        try:
            response, tokens_in, tokens_out, cost = llm.complete([{"role": "user", "content": "Reply with OK only."}])
            print(f"Connectivity OK. Tokens: {tokens_in} input / {tokens_out} output. Estimated API cost: ${cost:.6f}")
            return 0
        except Exception as exc:
            print(f"Connectivity failed ({type(exc).__name__}). No automatic retry.")
            return 1

    max_steps = int(os.getenv("MAX_STEPS", "6" if use_live_api else "10"))
    budget = float(os.getenv("BUDGET_LIMIT_USD", "0.01" if use_live_api else "0.25"))
    if max_steps < 1 or not math.isfinite(budget) or budget <= 0:
        raise SystemExit("MAX_STEPS and BUDGET_LIMIT_USD must be positive.")
    print(f"\n{run_notice(llm.label, llm.is_ai)}\nPress Ctrl+C to stop the run.\n")
    env = SandboxEnvironment()
    env.ensure_seeded()
    checkpoint = HumanCheckpoint(mode="interactive", approver=approver)
    tools = ToolRegistry(env, checkpoint_handler=checkpoint.request_approval, target_ticket_id=ticket_id)

    loop = AgentLoop(llm=llm, tools=tools, max_steps=max_steps, max_budget_usd=budget)
    prompt = f"Please inspect, triage, and resolve customer support ticket {ticket_id}."

    print(f"[Loop] Running with Max Steps: {max_steps}, Budget: ${budget:.2f}")
    trajectory = loop.run(task_id=f"RUN-{ticket_id}", prompt=prompt)
    saved = [e for e in env.audit_entries(run_id=trajectory.run_id) if e["event_type"] == "EXECUTED"]
    env.close()

    if trace_path:
        trace_path.parent.mkdir(parents=True, exist_ok=True)
        trace_path.write_text(trajectory.model_dump_json(indent=2), encoding="utf-8")

    print("\n" + "-" * 65)
    print(f"TRAJECTORY COMPLETED: Status = {trajectory.status}")
    print(f"Total Steps Executed: {trajectory.total_steps}")
    print(f"Model Attempts:       {trajectory.model_attempts}")
    print(f"Estimated Cost:       ${trajectory.total_cost_usd:.5f}")
    print(f"Duration:             {trajectory.duration_seconds}s")
    if trajectory.final_answer:
        writer = "AI-generated" if trajectory.is_ai else "Scripted"
        print(f"\nFinal Answer ({writer}. Compare it with the saved changes below.):\n{trajectory.final_answer}")
    elif trajectory.error_summary:
        print(f"\nTermination Notice:\n{trajectory.error_summary}")
    print("\nSaved changes (from the audit log):")
    for entry in saved:
        print(f"  - {entry['action_type']} {json.dumps(entry['payload'], ensure_ascii=False)}, "
              f"approved by {entry['approver']}")
    if not saved:
        print("  None")
    print(f"\nFull record: python main.py --audit {ticket_id}")
    print("=" * 65 + "\n")
    return 0 if trajectory.status == "SUCCESS" else 1


def main():
    parser = argparse.ArgumentParser(description="The Operator - Autonomous Triage and Remediator")
    parser.add_argument("--ticket", type=str, default="TKT-101", help="Ticket ID to process (default: TKT-101)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--eval", action="store_true", help="Run the offline evaluation suite")
    mode.add_argument("--reset", action="store_true", help="Reset sandbox database")
    mode.add_argument("--live", action="store_true", help="Use the configured Bloomi endpoint")
    mode.add_argument("--local", action="store_true", help="Use a real local Ollama model")
    mode.add_argument("--audit", metavar="TICKET", help="Show the audit log for a ticket")
    parser.add_argument("--approver", default="", help="Your name for the audit log (you are asked if this is missing)")
    parser.add_argument("--probe", action="store_true", help="One connectivity request; no tools or writes")
    parser.add_argument("--diagnose", nargs="?", const="local", choices=("local", "cloud", "mock"),
                        metavar="MODE", help="Check provider setup without a completion request (default: local)")
    parser.add_argument("--trace", type=Path, help="Save the interactive run's trajectory as JSON")
    args = parser.parse_args()
    if args.probe and not (args.live or args.local):
        parser.error("--probe requires --live or --local")

    if args.diagnose is not None:
        if args.eval or args.reset or args.live or args.local or args.audit or args.probe or args.trace:
            parser.error("--diagnose cannot be combined with --eval, --reset, --live, --local, --audit, --probe or --trace")
        return run_diagnostics(args.diagnose)

    if args.reset:
        env = SandboxEnvironment()
        env.reset()
        print("[Sandbox] Demo data restored. The audit log was kept.")
        env.close()
        return

    if args.eval:
        runner = EvalRunner()
        report = runner.run_all()
        return 0 if all(item["passed"] for item in report["scenario_results"]) else 1

    if args.audit:
        return show_audit(args.audit)

    if not re.fullmatch(r"TKT-[A-Za-z0-9_-]+", args.ticket):
        parser.error("--ticket must be a ticket ID, such as TKT-101")
    return run_interactive(args.ticket, use_live_api=args.live, trace_path=args.trace,
                           use_local=args.local, probe=args.probe, approver=args.approver)


if __name__ == "__main__":
    raise SystemExit(main())
