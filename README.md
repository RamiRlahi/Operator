# The Operator

**An AI agent that helps staff at an online shop handle customer-support tickets. The agent proposes changes, and a person approves or rejects each one.**

CS496 AI Engineering, Project 3 | Mediterranean Institute of Technology (MedTech), Fall 2026 | Instructor: Dr. Abdeldjalil Labed

| Start here | What it covers |
|---|---|
| [EU AI Act review (PDF, 2 pages)](ai_act_review.pdf) | Risk classification, human oversight, transparency, safety and data protection |
| [Full EU AI Act review (PDF)](ai_act_review_full.pdf) | The detailed review with all evidence, audit log examples and sources |
| [Project report (PDF)](report.pdf) | Design, results and limitations |
| [Walkthrough](WALKTHROUGH.md) | A 10-minute demo and a guide to the code |
| [Threat model](threat_model.md), [errors](errors.md) and [postmortem](postmortem.md) | Security, error handling and lessons learned |

**This is a course demo with fictional data.** Every change is saved in a local SQLite sandbox. No real money or email is sent. Do not use real customer data.

![Approval request showing the AI notice, customer message, order, refund limit, checks, policy and the agent's reason](docs/approval-request.png)

## Quick start (Windows)

You need Python 3.10 or newer. [Ollama](https://ollama.com/download) is needed only for local AI models.

1. Double-click **`setup.bat`** once.
2. To use real AI, start Ollama and download a model:

   | Computer | Model | Command |
   |---|---|---|
   | About 8 GB of RAM | `qwen2.5:3b` | `ollama pull qwen2.5:3b`, then add `OLLAMA_MODEL=qwen2.5:3b` to a file named `.env` |
   | About 16 GB of RAM | `qwen3:8b` (default) | `ollama pull qwen3:8b` |

3. Double-click **`start-dashboard.bat`**. It opens `http://127.0.0.1:8765`. Keep the launcher window open.
4. Choose a model mode and a ticket, then click **Run agent**. Check each request, enter your name, and approve or reject it.

**No Ollama?** Choose **Scripted demo · not AI**. It follows fixed rules and is clearly labelled.

**Click Reset sandbox once after updating from an older version, and before each demo.** Demo orders are dated 7 days before the last reset. After another 23 days, they are too old to refund. Resetting does not delete the audit log.

## How it works

```
 Ticket ──> AI model proposes one step ──> Python checks the rules ──> A person approves ──> SQLite sandbox
                     ^                              │                          │                    │
                     └────────── tool result ───────┴──────────────────────────┴────────────────────┘
                              Lookups, proposals, decisions, changes and errors ──> Audit log
```

The model has six tools. Reading data does not need approval, but **every new change does**.

| Tool | What it does | Needs approval? |
|---|---|---|
| `get_ticket` | Reads the selected ticket | No |
| `search_knowledge_base` | Reads company policy | No |
| `check_customer_status` | Reads the customer's name, registered email and orders | No |
| `update_ticket_status` | Changes the ticket's status and tags | **Yes** |
| `draft_reply` | Saves a draft to the registered email address | **Yes** |
| `execute_action` | Records a refund, password reset, order cancellation or email in the sandbox | **Yes** |

A run stops when the model gives a final answer, a person rejects a change or clicks **Stop run**, the model fails, or a limit is reached. The limits cover model requests, estimated cost and repeated actions.

## Safety controls

These rules are enforced in Python, so they do not depend on the model following its instructions.

| Control | How it works |
|---|---|
| **Human approval** | Each change needs its own approval and an approver's name. No response within 5 minutes in the dashboard means no. So does closing the terminal prompt. |
| **Information for reviewers** | Each request shows the customer's message, completed checks, policies read, the exact change and any reason the agent gave. Order requests also show the order, and refund requests show the remaining limit. |
| **Stop button** | Stops the run before its next step and discards any response the model is still writing. A pending request is rejected. Changes already saved are kept. |
| **Required checks** | Before refunds, resets, cancellations and emails, the agent must read the ticket and customer record in the same run. It must also read a matching policy (any policy for emails). |
| **Refund limits** | The order must belong to the customer, be at most 30 days old and not be cancelled. Total refunds for an order cannot exceed the price paid or $150, even across tickets and action keys. |
| **Restricted access** | Each run is limited to one ticket and its customer. Emails, resets and drafts can only go to the registered address. |
| **Audit log** | Records successful lookups, proposals, decisions, saved changes, and blocked or failed tool calls. Entries include the model and prompt version. Decisions and saved changes also name the approver. The app cannot edit or delete entries, and a reset keeps them. **If a required entry cannot be saved, the change is not made.** |
| **AI notices** | Shown at the start, on every approval request, and at the top of emails and drafts. The scripted demo is never described as AI. |
| **Less personal data** | The model does not receive the customer's plan or balance. |

## Results

### Tests and scripted evaluation (30 November 2026)

**All 94 tests pass** (rechecked on 1 December after the merge into `main`). The evaluation below uses the scripted demo, so it tests the application. **It does not measure how well an AI model performs.**

| Measure | Result |
|---|---|
| Scenarios passed | **35 of 35** |
| Prompt-injection scenarios passed | **7 of 7** |
| Recovery from simulated errors | **3 of 3** |
| Model-request limit exceeded | **0 times** |
| Step accuracy and tool-call precision | 75.71% each |
| Unnecessary tool calls per task | 1.03 |
| Typical time per task (median / 95th percentile) | 0.02 s / 0.04 s |
| Estimated cost per task / per 100 tasks | $0.00119 / $0.1191 (example prices, not actual spending) |

Step accuracy and precision were 72.67% in the previous version. The new version changed the agent's rules and the expected steps in four scenarios: each now includes both required lookups. **The two scores are therefore not directly comparable.**

### Real AI models

Each local model ran the same four scenario IDs with automatic test approvals.

| Model | Version tested | Passed | Time per scenario |
|---|---|---|---|
| Qwen3 8B | 29 November, **before** these changes | 3 of 4 | Median 5 s |
| `qwen2.5:3b` | 30 November, **current code** | 1 of 4 | 4–31 s |
| `qwen3.5:4b` | 30 November, **current code** | 2 of 4 | 52–187 s |

The Qwen3 8B result is the team's saved result from older code and less strict scenarios. Its SCN-029 run passed even though the model reset a password without checking the policy or customer record. **The current code blocks this, and SCN-029 now requires both lookups.** Qwen3 8B has not been retested.

We kept the strict scoring, which requires tool calls in a fixed order. The five failed runs were:
- **Four runs completed the correct refund or reset after all required checks**, but made two lookups in a different order. One `qwen2.5:3b` run also saved an unnecessary draft.
- **One `qwen2.5:3b` run proposed a draft instead of a refund.** The test rejected it, so nothing was saved.

No run made an incorrect refund, reset or cancellation. Four scenarios are too few to show that a model is reliable.

We also completed two refunds through the dashboard with `qwen2.5:3b`, using a script to click the approval buttons. In the saved run, the model first tried to make the refund without reading the policy, and **the new control blocked it** ([audit log](verification/dashboard-audit-2026-11-30.json)). In both runs, it wrote a draft promising the refund in "5-7 business days", **which is not in company policy**. This is why people must check AI-written text.

Full results are in [`verification/`](verification/):
- **Current version:** files ending in `2026-11-30`
- **Previous version:** `offline.json`, `local.json` and `local-before-fix.json`

## Commands

Run these from the project folder after `setup.bat`:

```bat
.venv\Scripts\python main.py --diagnose
.venv\Scripts\python main.py --diagnose cloud
.venv\Scripts\python main.py --diagnose mock
.venv\Scripts\python main.py --local --ticket TKT-101 --approver "Your name"
.venv\Scripts\python main.py --audit TKT-101
.venv\Scripts\python main.py --local --probe
.venv\Scripts\python main.py --local --ticket TKT-101 --trace logs/demo.json
.venv\Scripts\python main.py --reset
.venv\Scripts\python -m pytest -q
.venv\Scripts\python main.py --eval
.venv\Scripts\python -m eval.local_eval
```
The diagnostics command defaults to local Ollama and checks that the server and configured model are available. Cloud diagnostics validate local configuration only and do not contact the provider; `--live --probe` sends one request to test connectivity. The dashboard's **Check model setup** button runs the same checks for the selected mode.

| Command | What it does |
|---|---|
| `main.py --local` | Uses the local Ollama model. Without `--local` or `--live`, the scripted demo runs. |
| `main.py --audit TICKET` | Shows a ticket's audit log |
| `main.py --reset` | Restores the demo data and keeps the audit log |
| `main.py --local --probe` | Checks the connection to Ollama |
| `main.py --trace FILE` | Saves a run as JSON. Add it to a command that runs a ticket. |
| `python -m pytest -q` | Runs the tests |
| `main.py --eval` | Runs the 35 scripted scenarios in a temporary database |
| `python -m eval.local_eval` | Runs four scenarios with the local model and automatic test approvals |

`start.bat` opens a simple terminal menu.

## Settings

Copy `.env.example` to `.env` to change these settings. **Never commit `.env`.**

| Setting | Default | Purpose |
|---|---|---|
| `COMPANY_NAME` | `Example Shop` | Company named in AI notices |
| `SUPPORT_CONTACT` | `support@example.com` | Human contact given to customers |
| `OLLAMA_MODEL` | `qwen3:8b` | Local model |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Ollama address. Only addresses on this computer are accepted. |
| `OLLAMA_NUM_GPU` | Unset (automatic) | Set to `0` to force CPU inference if the GPU runtime fails. |
| `MAX_OUTPUT_TOKENS` | `500` | Local model response limit (1–1000) |
| `MAX_STEPS` | 10, or 6 in cloud mode | Maximum model requests per run |
| `BUDGET_LIMIT_USD` | 0.25, or 0.01 in cloud mode | Estimated cost limit, checked between requests |
| `BLOOMI_*` | Empty | Cloud service settings |

**Cloud mode sends ticket and customer data to the provider.** Use fictional data only. It is off by default, and local mode never switches to it. The estimated cost limit can be exceeded by one response, so it is not a billing limit.

No cloud model has been tested. The course did not supply a cloud address or model. The API key was provided as an image, and two attempts to list models with the transcribed key returned HTTP 401. No text-generation requests were made ([details](verification/provider-check.json)).

## Known limitations

- **There is no login.** Approvers type their own names, so the app cannot verify who they are.
- **The audit log is protected only within the app.** Someone who can edit the database file could change it. The log also contains personal data, and no retention period is set.
- **The database, logs and downloads are not encrypted.**
- **AI-written text has a visible notice, but no robust machine-readable mark.**
- **Saved actions cannot be undone individually.** Reset restores all the demo data.
- **Prompt-injection protection has had limited testing.** The scripted demo recognises known attack phrases. Each real model was tested on one attack.
- **Final answers can be wrong.** Compare them with the saved changes shown from the audit log.

The [EU AI Act review](ai_act_review.md) lists what must be done before real use.

## Project structure

```
agent/          Agent loop, models, tools, approvals, refund rules and AI notices
sandbox/        SQLite database, audit log and demo data
eval/           35 evaluation scenarios and their scoring
tests/          94 automated tests (AI Act controls: test_ai_act_controls.py)
verification/   Saved evaluation results
docs/           Screenshot
dashboard.py    Local dashboard server (page: dashboard.html)
main.py         Command-line app
```

The current PDFs are `report.pdf`, `ai_act_review.pdf` (2-page version) and `ai_act_review_full.pdf`. Their text is in `report.md`, `ai_act_review.md` and `ai_act_review_full.md`. Files in `output/pdf/` and the PDF scripts in the main folder are from earlier versions.

## Contributions

This table uses the Git history and the team's account. **Each member should check it before submission.**

| Member | Contribution shown in Git |
|---|---|
| Rami | Initial code (`3df4778`), demo approvals and data (`c4b6413`), report updates (`646dd03`, `8deefea`), the merge of the AI Act work into `main` (`2a607ec`) and the 2-page AI Act review (`2fd61c4`). The first two use an earlier alias with the same Git email address. |
| Lassaad | Tools, validation, safety, agent loop, evaluation, tests and documentation (`1f8ac6b`, merged in `ad26c81`), local AI, launchers and results (`23a0587`), and the dashboard (`8eceebd`, `9d40349`) |
| Anis | EU AI Act controls, review and real-model evidence (`b0584bb`, `f6cd928`, `b941b22`, merged in pull request #2). Three earlier commits on the [`ANIS` branch](https://github.com/anischelly26/Operator/tree/ANIS) (`8cb604f`, `e32f10d`, `631791f`) are the source of the refund rules in `agent/refunds.py`. |
| Louay | Mode-specific failure guidance in the dashboard, with tests (`d2f7d9c`) |

**AI assistance:** Codex helped with the 29 November version at Lassaad's request. Claude Code helped with the 30 November AI Act review, controls, tests and documents, and with the 1 December merge, the 2-page AI Act review and the report update. AI assistance does not count as a team member's work. Each member must review the code and be able to explain it.
