"""Small terminal interface; all execution uses the existing agent and approval gate."""
import re
from pathlib import Path
from main import run_interactive


def main():
    while True:
        print("\nTHE OPERATOR\n1. Real local LLM (Ollama)\n2. Cloud API (.env required)"
              "\n3. Offline scripted demo (not an LLM)\n4. Local connectivity check\n0. Exit")
        choice = input("Mode [1]: ").strip() or "1"
        if choice == "0":
            return
        if choice not in {"1", "2", "3", "4"}:
            continue
        ticket = "TKT-101" if choice == "4" else input("Ticket [TKT-101]: ").strip() or "TKT-101"
        if not re.fullmatch(r"TKT-[A-Za-z0-9_-]+", ticket):
            print("Invalid ticket ID.")
            continue
        try:
            run_interactive(ticket, use_live_api=choice == "2", use_local=choice in {"1", "4"},
                            probe=choice == "4", trace_path=Path("logs") / f"{ticket}-latest.json")
        except (SystemExit, ValueError) as exc:
            print(f"Configuration error: {exc}")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nClosed. No further actions will be executed.")
