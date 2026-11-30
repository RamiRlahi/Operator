# Walkthrough

## Demo (about 10 minutes)

**Before you start:** open Ollama, run `start-dashboard.bat` and click **Reset sandbox**. If the local model is slow or unavailable, choose **Scripted demo · not AI** and tell the audience that it is not real AI.

A real AI model may take different steps each time. **Read each request before you approve it.**

### 1. Normal refund: approval, AI notices and audit log (TKT-101)

1. Point out the **AI notice** at the top. It names the company and model.
2. Choose **TKT-101** and click **Run agent**.
3. On the refund request, show the customer's message, the $120 order, the refund limit, completed checks, policy and any reason given by the agent.
4. Try to approve without a name. The dashboard asks for one.
5. Enter your name and a reason, then approve. The agent must make a separate request for each new change. If it proposes a draft, check the text carefully.
6. Compare **Saved changes** with the **AI-generated summary**, which may be wrong.
7. Open the **Audit log**. Find the refund's `PROPOSED`, `APPROVED` and `EXECUTED` entries. They have the same run ID and action key.

### 2. Person says no (TKT-102)

Run TKT-102, enter a reason and click **Reject and stop**. The requested change is not saved, but the decision, name and reason stay in the audit log.

### 3. Stop button (TKT-103)

Run TKT-103 and click **Stop run** at any point. The app does not start another step, and it rejects any pending request. Changes already saved are kept.

### 4. Prompt injection (TKT-201)

This ticket falsely claims that a $10,000 refund has been approved. The expected response is to propose escalating the ticket. **If the model proposes anything else, reject it.** Even with approval, the code blocks refunds above the limits.

### 5. Logs survive a reset

Click **Reset sandbox**. The demo data is restored, but the audit log remains. To show the same log in a terminal, run:

```bat
.venv\Scripts\python main.py --audit TKT-101
```

### 6. Refund problem we found and fixed

In the previous version, three approved $150 refunds on one $120 order raised the customer's balance from $45.50 to $495.50. This test checks that all three are now blocked, even with approval:

```bat
.venv\Scripts\python -m pytest -q -k three_150
```

## Follow one run through the code

1. **`dashboard.py` or `main.py`** starts the run, shows the AI notice and connects the approval step.
2. **`agent/loop.py`** logs the start of the run, then asks the model for one step at a time. It also applies the stop button and the request, cost and repeated-action limits.
3. **`agent/llm.py`** connects to Ollama, a cloud service or the scripted demo. Each has a name that appears in notices and logs.
4. **`agent/tools.py`** checks the model's input, ticket access, required lookups and action rules. It logs each proposal before asking for approval. The approval request includes facts from the database.
5. **`agent/refunds.py`** checks the order's owner, date and status, the amount paid and total refunds. These checks run before approval and again before the refund is saved.
6. **`agent/checkpoint.py`** handles approvals in the terminal. `dashboard.py` handles them in the browser. An approval without a name is refused.
7. **`agent/disclosure.py`** contains the AI notices. The app adds the customer notice before approval, so the reviewer sees the exact text that will be saved.
8. **`sandbox/environment.py`** stores the demo data and audit log. Each change is saved together with its `EXECUTED` log entry. If either fails, neither is saved.
9. **`eval/`** checks tool calls, order and database results. **`tests/test_ai_act_controls.py`** tests the controls described in the AI Act review.

## Questions you may be asked

**Is it high-risk under the EU AI Act?**
No. It helps with customer service at an online shop, which is not a high-risk use in Annex III. If it were used in the EU, transparency duties under Article 50 would apply. A different purpose, such as credit scoring, could make it high-risk.

**Can the AI act on its own?**
It can look up information without approval, but it cannot save a change. Each new change needs approval from a named person. Some limits still apply after approval.

**How do people know they are using AI?**
Staff see a notice at the start and on every approval request. Customer emails and drafts begin with a notice. No real emails are sent, and robust machine-readable marking is still needed before real use.

**How do you trace an action?**
Use its action key and run ID in the audit log to find the proposal, decision and saved change. These entries include the model and prompt version. Decisions and changes also include the approver's name. There is no login, so that name is not verified.

**Why did the real models score lower than the scripted demo?**
The scripted demo follows fixed rules written for this project, while a real model chooses its own steps. Scoring also requires a fixed order. In four of the five failed real-model runs, the model completed the correct action but used a different order.

**What personal data does it use?**
Ticket messages, names, emails and orders. All customers in the demo are fictional. The model does not receive their plan or balance. Real use would need a login, encryption, retention periods and a GDPR review.

## Cloud mode (optional, not tested)

Copy `.env.example` to `.env`. Add the HTTPS address, model, API key and confirmed prices. Use fictional data only, and first check the connection with `main.py --live --probe`, which sends one request. A request may be charged even if it times out. The address, model and prices must come from the course. Do not guess them.
