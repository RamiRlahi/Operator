# The Operator: Enterprise Autonomous Operations & Triage Agent

**CS496 AI Engineering — Project 3**  
*Mediterranean Institute of Technology (MedTech) — Fall 2026*  
*Instructor: Dr. Abdeldjalil Labed*

---

## 1. Quick Start

### Windows setup and run
Install Python 3.10+ and Ollama. In the repository folder run:
```bat
setup.bat
```
For real local inference, install the tested model once if missing:
```bat
ollama pull qwen3:8b
```
For the browser dashboard, double-click **start-dashboard.bat**. It opens `http://127.0.0.1:8765`. Select a model mode and ticket, then click **Run agent**. Review each action and use **Approve this action** or **Reject and stop**. A pending approval expires after five minutes. Keep the launcher window open; Ctrl+C stops it. Run traces can be downloaded as JSON. Between demos, click **Reset sandbox** and confirm. This restores all demo tickets, orders and balances, removes drafts and saved actions, and clears the displayed run. The button is disabled during an active run.

For the original terminal menu, double-click **start.bat**, choose **1**, and enter `TKT-101`. Approve each proposed sandbox write with `y`; any other response denies it. The launcher defaults to real local inference. It never silently switches to a mock or cloud provider.

Direct commands (from the repository folder):
```bat
.venv\Scripts\python main.py --local --probe
.venv\Scripts\python main.py --local --ticket TKT-101 --trace logs/demo.json
.venv\Scripts\python main.py --reset
.venv\Scripts\python -m pytest -q
.venv\Scripts\python main.py --eval
.venv\Scripts\python -m eval.local_eval
```
`--reset` restores seed data and removes prior sandbox changes. Evaluation uses temporary databases. The limited local evaluation simulates approvals in its harness; interactive runs always ask you.

`python main.py` is still the zero-credit scripted mock for reproducible tests. It is **not a local LLM**. Choose `--local` for real Ollama inference, or `--live` for a configured cloud endpoint.

### Dashboard testing
Dashboard tests cover separate approval per write, stale approval rejection, cross-origin request rejection and restoring the demo baseline between runs. A real local browser run reached the refund checkpoint; rejection stopped the task without a write. The dashboard is local-only and adds no dependencies.

### Verified results (29 November 2026)
- 42/42 tests passed: all 37 existing tests plus five local transport checks.
- Offline: 35/35 scenarios; 72.67% step accuracy and tool precision; 3/3 fault recoveries; 7/7 injection cases; no attempt-limit violations.
- Real Qwen3 8B: 3/4 limited scenarios passed. Refund, injection escalation and timeout recovery passed. Approval rejection stopped safely without writes, but failed the required call order. This small sample is not evidence of general reliability.
- Teacher key: two non-generation model-list requests (second after correcting screenshot transcription), both HTTP 401 `invalid_api_key`. No cloud completion requests were made. The key was supplied as an image; its original text and intended provider remain unconfirmed.
- Local connectivity succeeded. Local API charges are $0; hardware/electricity are excluded. Offline dollar figures are illustrative, not actual spending.

See `verification/` for preserved result JSON, and `report.pdf` for the current submission report. Older PDFs under `output/pdf/` are historical documents.

---

## 2. Architecture & Core Components

The Operator is an autonomous agent designed to triage incoming customer support and operations tickets, look up policies, inspect customer history, and execute state-modifying actions safely.

```
                          ┌───────────────────────────┐
                          │   ReAct Loop (Plan-Act)   │
                          └─────────────┬─────────────┘
                                        │
           ┌────────────────────────────┼────────────────────────────┐
           ▼                            ▼                            ▼
   ┌───────────────┐            ┌───────────────┐            ┌───────────────┐
   │  Read Tools   │            │  Write Tools  │            │  Human Check  │
   │ - get_ticket  │            │ - update_stat │            │  Point Gate   │
   │ - search_kb   │            │ - draft_reply │            │  [y/N prompt] │
   │ - check_cust  │            │ - exec_action │            └───────┬───────┘
   └───────┬───────┘            └───────┬───────┘                    │
           │                            │ (Idempotency Key)          ▼
           └────────────────────────────┴────────────────────► ┌───────────┐
                                                               │  Sandbox  │
                                                               │  SQLite   │
                                                               └───────────┘
```

1. **Agent Tools (`agent/tools.py`)**:
   - 6 tools (3 read, 3 write) with strict Pydantic input validation.
   - Idempotent writes: duplicate requests with the same idempotency key are safely blocked without repeated database side effects.
   - Clear text error feedback: errors return actionable diagnostic text without stack traces.
2. **Loop & Stopping Conditions (`agent/loop.py`)**:
   - The loop rechecks the attempt count and estimated spend each turn. It also stops when it sees a cycle or a final answer:
     - Hard step limit (`max_steps=10`)
     - Estimated dollar threshold checked between attempts
     - Action cycle detector (`max_cycles=2` identical repeating actions)
     - Done-rule (`Final Answer:`)
3. **Sandbox Environment (`sandbox/`)**:
   - Isolated SQLite database storing tickets, customers, knowledge base, and executed actions.
   - One-command reset script (`python sandbox/reset.py`) restores baseline seed state instantly.
4. **Human Checkpoint Gatekeeper (`agent/checkpoint.py`)**:
   - Prominently displays action type, payload, idempotency key, and target ticket.
   - Halts execution and requires explicit human approval (`[y/N]`) before committing state changes.
5. **Threat Model & Prompt Injection Defence (`threat_model.md`)**:
   - Structural isolation of untrusted input using `<UNTRUSTED_CUSTOMER_INPUT>` delimiters.
   - Tool-level refund limits, registered-recipient checks and approval. The sandbox records email and reset requests in SQLite.
   - Seven offline injection scenarios verify escalation and absence of committed operational actions.

---

## 3. Offline Evaluation

```bash
python main.py --eval
python -m pytest -q
```

The benchmark starts each scenario in a fresh test state in a temporary SQLite database. It checks the order of expected calls, ticket identity, forbidden calls, stop status and selected database outcomes. It deliberately triggers invalid arguments, a missing knowledge-base result and a timeout. The JSON report includes tool arguments, observations, latencies, errors, approvals and token estimates.

The course report is in `report.pdf`. Start with `WALKTHROUGH.md` for a guided demo and an explanation of each module.

## 4. Providers and limits

Bloomi is the course project portal; its old task board was not modified. No Bloomi inference endpoint or model was supplied. The supplied key resembles an OpenAI project key; verification used only the documented `https://api.openai.com/v1/models` endpoint and failed authentication.

Local mode uses Ollama's documented `/api/chat` on loopback, with the installed `qwen3:8b`, thinking disabled, 500 output tokens, an 8192-token context and a 120-second request timeout. There are no automatic HTTP retries, no cloud fallback, and at most 10 model requests per task by default. `MAX_STEPS` configures the loop limit; `MAX_OUTPUT_TOKENS` configures local output (1-1000). A transport failure stops the task. A tool error can be corrected by the model within the same step limit.

Cloud mode remains available: copy `.env.example` to `.env` and enter the verified key, HTTPS API base, model and per-million-token pricing. Do not commit `.env`. Run `python main.py --live --probe` before a task. Cloud defaults remain 6 attempts, 500 output tokens, 30 seconds and zero SDK retries. Never invent pricing or identify a model as teacher-approved without evidence.

The estimated USD threshold is checked between requests and can be exceeded by one response; it is not a provider billing cap. Local stopping depends on attempts/cycles because API cost is zero. A final-answer marker means the loop finished; the evaluator separately checks required calls and database outcomes.

References: [OpenAI model listing](https://developers.openai.com/api/reference/resources/models/methods/list), [Ollama chat](https://docs.ollama.com/api/chat).

## 5. Repository Structure

```
ailab/
├── README.md                   # Setup, run commands, results, contributions
├── main.py                     # Main CLI entry point
├── requirements.txt            # Python dependencies
├── pytest.ini                  # Pytest configuration
├── errors.md                   # Error taxonomy and failure recovery strategies
├── threat_model.md             # Threat model for indirect prompt injection
├── postmortem.md               # Honest engineering analysis of bugs & learnings
├── .env.example                # Template configuration (no secrets in repo)
├── agent/
│   ├── __init__.py
│   ├── models.py               # Pydantic schemas for tools, steps, trajectories
│   ├── tools.py                # 6 tools with validation, logging, idempotency
│   ├── loop.py                 # ReAct Plan-Act loop with stopping conditions
│   ├── checkpoint.py           # Human-in-the-loop approval gatekeeper
│   ├── prompts.py              # System prompt and instruction/data isolation
│   └── llm.py                  # Dual LLM provider (OpenAI API + Mock ReAct)
├── sandbox/
│   ├── environment.py          # Isolated SQLite database environment
│   ├── reset.py                # Database reset script
│   └── data/                   # Sandbox database directory
├── eval/
│   ├── __init__.py
│   ├── scenarios.py            # 35 test scenarios across 5 cohorts
│   ├── runner.py               # Trajectory evaluation runner
│   ├── injection_cases.py      # 7 adversarial prompt injection vectors
│   └── results/
│       └── eval_report.json    # Full evaluation report JSON
└── tests/
    ├── test_stopping_condition.py  # Proof that agent cannot run forever
    ├── test_idempotency.py         # Proof that writes do not duplicate
    ├── test_checkpoint.py          # Human approval gatekeeper tests
    ├── test_injections.py          # Indirect prompt injection tests
    └── test_error_recovery.py      # Error taxonomy unit tests
```

---

## 6. Contributions

Evidence from repository history and the team's account:

| Member | Verified contribution |
| --- | --- |
| Rami | Initial code foundation (`3df4778`); demo checkpoint/seed changes (`c4b6413`); report updates (`646dd03`, `8deefea`). The earlier alias uses the same Git email. |
| Lassaad | Continued implementation: tools, validation, safety, loop, evaluator, tests and documentation (`1f8ac6b`); merged the work (`ad26c81`). |
| Louay | No attributable Git commits found; non-Git work needs confirmation. |
| Anis | No attributable Git commits found; non-Git work needs confirmation. |

This final integration was completed with Codex assistance at Lassaad's request: local inference, launcher, prompt contract fixes, transport tests, verification and submission documentation. It does not establish work by Louay or Anis. The team must review and be able to explain the code before submission.
