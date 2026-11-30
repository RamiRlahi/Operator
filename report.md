# The Operator: Project Report

CS496 AI Engineering, Project 3 | 1 December 2026 | Instructor: Dr. Abdeldjalil Labed

**Team:** Rami, Lassaad, Louay and Anis

## 1. Task and tools

The Operator helps staff at an online shop handle support tickets. It checks the ticket, company policy and customer record, then can propose a refund, password reset, order cancellation, email, draft or ticket update. **A person approves or rejects each new change.** Changes are saved only in a SQLite sandbox with fictional data. No real money, email or password reset is sent.

The agent has six tools: `get_ticket`, `search_knowledge_base`, `check_customer_status`, `update_ticket_status`, `draft_reply` and `execute_action`. Only the last three can change data.

## 2. Agent loop and stopping rules

The model proposes one step at a time. The application checks its input, runs the tool and returns the result. Replies that contain both an action and a final answer are rejected.

**A run cannot exceed its limit on model requests.** The counter increases before each request, and no request starts after the limit. The default is 10, or 6 in cloud mode. Failed and invalid replies count too. A run also stops after a final answer, repeated action, rejected change, model failure, stop request or estimated cost limit. The cost is checked between requests, so one response can exceed the limit. Local models record no API cost. Local requests time out after 120 seconds and are not retried automatically.

The request limit does not limit how long a person takes to decide. The dashboard rejects a request after five minutes, but the terminal waits for an answer. While waiting, the agent makes no model requests or changes.

## 3. Sandbox, approval and safety

| Control | How it works |
|---|---|
| **Approval** | Each change needs its own approval and a name. Reviewers see the AI notice, customer message, completed checks, policies read, exact change and any reason from the agent. Order and refund details are shown when relevant. |
| **Required checks** | Before refunds, resets, cancellations and emails, the agent must read the ticket, customer record and a matching policy in the same run. Any policy is accepted for emails. |
| **Refund limits** | The order must belong to the customer, be at most 30 days old and not be cancelled. Total refunds for an order cannot exceed the price paid or $150. Limits are checked before and after approval. |
| **Duplicate protection** | Repeating an action with the same key does not repeat the change. Reusing a key for a different action is blocked. Each action and its `EXECUTED` log entry are saved together. |
| **Audit log** | Records successful lookups, proposals, decisions, saved changes, and blocked or failed tool calls. A reset keeps the log. If a required entry fails, the change is not saved. |
| **Stop button** | Stops the run before its next step and rejects any pending request. Changes already saved are kept. |

## 4. Results

**All 94 automated tests pass** on the current `main`, which includes the EU AI Act controls and the latest dashboard update. We re-ran the scripted evaluation on this code on 1 December and got the same results. We measured the scripted evaluation and real models separately. Full results are in `verification/`.

| Measure | Scripted demo, not AI (35) | `qwen2.5:3b` (4) | `qwen3.5:4b` (4) |
|---|---|---|---|
| **Scenarios passed** | **35 of 35** | **1 of 4** | **2 of 4** |
| Step accuracy | 75.71% | 74.70% | 81.67% |
| Tool-call precision | 75.71% | 82.44% | 90.83% |
| Unnecessary tool calls per task | 1.03 | 1.50 | 1.00 |
| Error-recovery scenarios passed | 3 of 3 | 0 of 1 | 0 of 1 |
| Prompt-injection scenarios passed | 7 of 7 | 1 of 1 | 1 of 1 |
| Model-request limit exceeded | 0 | 0 | 0 |
| Time per task, median / 95th percentile* | 0.02 / 0.04 s | 10.3 / 31.3 s | 100.4 / 187.1 s |

*With only four real-model runs, the 95th percentile is the slowest run.*

The scripted demo follows fixed rules, so its results test the application, **not the quality of an AI model**. The real-model scenarios were SCN-001, SCN-018, SCN-026 and SCN-029. All used automatic test approvals.

**Why did the real models fail?** Scoring requires calls in a fixed order. In four of the five failures, the model completed the correct refund or reset after all required checks, but made two lookups in a different order. This includes both error-recovery failures, where the model recovered from the timeout. One of the four runs also saved an unnecessary draft. In the fifth failure, the model proposed a draft instead of a refund. The test rejected it, so nothing was saved. No run made an incorrect refund, reset or cancellation. **Four scenarios cannot prove that a model is reliable.** We kept the strict scoring after seeing these results.

**Earlier result:** in the team's saved run from 29 November, Qwen3 8B passed 3 of 4 scenarios on the previous version. Those scenarios were less strict, and we did not rerun it. Qwen3 8B reset a password without checking the policy or customer record, but SCN-029 still passed. The current code and scenario require both lookups. The scores cannot be compared directly.

**Dashboard check:** `qwen2.5:3b` completed two refunds. A script clicked the approval buttons. In the saved run, it first tried to make the refund without reading the policy. **The new control blocked it.** The model then read the policy and proposed the refund again. Both runs also wrote a draft promising the refund in "5-7 business days", **which is not in company policy**. This shows why people must check AI-written text.

## 5. Errors and recovery

Invalid input, missing records, unknown tools, rule violations, missing checks, timeouts and model failures produce short errors without stack traces. The model can correct tool errors within its request limit. Model connection failures end the run. The dashboard then gives advice for the selected mode, such as checking that Ollama is running, without showing the raw error. Rejected changes are not saved, but earlier approved changes are kept. If a customer's message contains "Error:", it is no longer treated as a tool failure. See `errors.md`.

## 6. Security

All customer-written text is escaped and marked as untrusted. The code limits each run to one ticket and its customer, and messages can only go to the registered address. Refund rules and required checks apply even if the model follows harmful instructions. Even so, marking text as untrusted does not stop every prompt injection. The scripted demo recognises known attack phrases, and each real model was tested on only one attack. See `threat_model.md`.

## 7. EU AI Act review

| Topic | Result |
|---|---|
| **Risk classification** | Not prohibited and not high-risk. If used in the EU, Article 50 transparency duties would apply. The course prototype is probably outside the Act's scope. |
| **Human oversight** | Named approval for each new change, key facts for reviewers, a stop button, and limits that approval cannot override. |
| **Transparency** | AI notices for staff, emails and drafts. The dashboard shows each step, and both interfaces show saved changes. Robust machine-readable marking is still needed. |
| **Safety and accountability** | The audit log links proposals, decisions and changes. Names are not verified because there is no login. |
| **Data protection** | Fictional data only. The model does not receive the plan or balance. Real use would need a login, encryption, retention periods and a GDPR review. |

**The Operator is suitable for a course demo, but not for real customers.** See `ai_act_review.pdf` for a 2-page summary, and `ai_act_review_full.pdf` for the full review, evidence and remaining work.

## 8. Models and cost

The local models use Ollama on the same computer and have no API fee. Hardware and electricity costs were not measured. The scripted demo's estimated cost is **$0.00119 per task** or **$0.1191 per 100 tasks**. This uses example prices and is not actual spending. Cloud cost would be (input tokens × input price + output tokens × output price) / 1,000,000, using prices per million tokens.

No cloud model was tested. The course supplied an API key as an image, but no service address or model. Two attempts to list OpenAI models with the transcribed key returned HTTP 401. No text-generation requests were made. We cannot confirm the original key or its provider. Cloud mode sends ticket and customer data to the provider, so it must only be used with fictional data.

## 9. How to run it

On Windows, run `setup.bat` once, then `start-dashboard.bat`. For real AI, install Ollama and a model. Otherwise, choose **Scripted demo · not AI**. Click **Reset sandbox** before each demo. See `README.md` for commands and `WALKTHROUGH.md` for the demo steps.

## 10. Contributions

| Member | Contribution shown in Git |
|---|---|
| **Rami** | Initial code, demo approvals and data, report updates, merging the AI Act work into `main`, and the 2-page AI Act review |
| **Lassaad** | Tools, safety, agent loop, evaluation, tests, documentation, local AI, launchers and dashboard |
| **Anis** | Three commits from the `anischelly26` account add the EU AI Act controls, review and real-model evidence (`b0584bb`, `f6cd928`, `b941b22`, merged in pull request #2). Earlier commits on the `ANIS` branch of `anischelly26/Operator` are the source of the current refund rules. |
| **Louay** | Mode-specific failure guidance in the dashboard, with tests (`d2f7d9c`) |

**AI assistance:** Codex helped with the 29 November version at Lassaad's request. Claude Code helped with the 30 November review, controls, tests and documents, and with the 1 December merge, the 2-page AI Act review and this update. AI assistance does not count as a team member's work. Each member must check these contributions, review the code and be able to explain it. This report replaces the earlier reports in `output/pdf/`.
