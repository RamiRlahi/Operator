# EU AI Act Review: The Operator

CS496 AI Engineering, Project 3 | Instructor: Dr. Abdeldjalil Labed | 30 November 2026

**Code reviewed:** commit `b0584bb` on the `ai-act-review` branch of `RamiRlahi/Operator`. It builds on the team's previous version, `9d40349`.

**Law:** EU AI Act (Regulation (EU) 2024/1689), including the changes made by Regulation (EU) 2026/1744, as of 27 July 2026.

*This is a course assessment, not legal advice.*

## Summary

The Operator helps staff at an online shop handle support tickets. An AI model proposes changes, and a person approves or rejects each one. The demo uses fictional data and a local database. It does not send real money or email.

| Required topic | Our answer |
|---|---|
| **1. Risk classification** | **Not prohibited and not high-risk.** If used in the EU, it would have transparency duties under Article 50. This is often called "limited risk", although the Act does not use that term. |
| **2. Human oversight** | **A named person must approve each new change.** They see the key facts first, and can reject it or stop the run. Some limits apply even after approval. |
| **3. Transparency** | **Staff see an AI notice at the start and on every approval request.** Customer emails and drafts begin with one. The dashboard shows each step, and both interfaces show the changes that were saved. |
| **4. Safety and accountability** | **Important safety rules are enforced in code.** An audit log, which a reset does not delete, links each proposal, decision and saved change. |
| **5. Data protection** | **The demo uses fictional data only.** The model does not receive a customer's plan or balance. Real use would need more protection and a GDPR review. |

**Conclusion: the Operator is suitable for a course demo with fictional data, but not for real customers.** Section 6 lists what is missing.

We reviewed the previous version first, **found serious problems and fixed the main ones**:

| Problem in the previous version | Current version |
|---|---|
| Three approved $150 refunds on one $120 order raised the balance from $45.50 to $495.50. | Total refunds for an order cannot exceed the price paid or $150. The same test is now blocked. |
| Qwen3 8B reset a password without checking the policy or customer record. The test scenario (SCN-029) still passed. | The code and the scenario now require both lookups. |
| Approval decisions were kept only in memory, without a name. | Decisions, names, reasons and times are saved in a log that a reset does not delete. |
| There was no clear AI notice for staff or customers. | The application adds the notices itself. |
| Reviewers saw few facts, and there was no stop button. | Reviewers see the key facts, and the dashboard has a stop button. |

![Approval request with the AI notice, customer message, order, refund limit, completed checks, policy, agent's reason and exact change](docs/approval-request.png)

*A real approval request in the dashboard, using the local model `qwen2.5:3b` and fictional data.*

## Scope and roles

| Question | Assessment |
|---|---|
| **Is it an AI system?** | **Yes**, when it uses a local or cloud AI model (Article 3(1)). The scripted demo follows fixed rules written by people, so it is unlikely to qualify on its own (Recital 12). The app never describes it as AI. |
| **Who is responsible?** | If the team released it under its name, the team would be the **provider**. A company using it would be the **deployer**. The team uses existing models without retraining them. Any duties for general-purpose AI models would fall on their providers. |
| **Does the Act apply now?** | **Probably not.** Article 2(8) excludes development and testing before a system is released or put into use. That exclusion does not cover real-world testing, but we use only fictional data. |
| **When could it apply?** | If the system were released or put into use in the EU, or its output were used there. This could include a provider or deployer based in Tunisia (Article 2(1)(a) and (c)). |

The rest of this review covers the **intended use**: helping staff at an online shop handle customer-support tickets.

## 1. Risk classification

**Result: not high-risk, with transparency duties under Article 50.** Classification depends on what a system is intended to do. Being able to propose refunds does not by itself make it high-risk.

| Question | Answer | Reason |
|---|---|---|
| Is the use prohibited? (Article 5) | No | It does not manipulate or exploit people, or do social scoring, crime prediction, biometrics or emotion recognition. It does not create images, audio or video. |
| Is it a regulated product or safety component? (Article 6(1), Annex I) | No | It is customer-service software. Under Article 6(1a), systems used only for non-safety service efficiency or automation are not safety components. |
| Is it a high-risk use? (Article 6(2), Annex III) | No | It does not match any of the eight areas. The closest ones are explained below. |
| Are there transparency duties? (Article 50) | **Yes, in real use** | It interacts with staff and can write messages to customers. |

| Closest Annex III area | Why it does not apply |
|---|---|
| **1. Biometrics** | Password resets compare email addresses, not biometric data. |
| **2. Critical infrastructure** | It does not control infrastructure. We removed the broad phrase "system operations" from its instructions. |
| **4. Employment** | It does not assign work based on personal traits or evaluate staff. |
| **5(a). Public benefits** | Shop refunds are not essential public benefits. |
| **5(b). Credit scoring** | It does not assess creditworthiness, and the model no longer receives the customer's balance or plan. |

The exceptions in Article 6(3) apply only to uses listed in Annex III, so we do not rely on them. The documentation duty in Article 6(4) does not apply either.

**A different use could change this result.** The system's instructions forbid using its tools for credit, insurance, public benefits, employment, emergency services or infrastructure decisions ([prompts.py](agent/prompts.py#L8)). Any of these uses would need a new assessment. High-risk rules for Annex III systems apply from 2 December 2027 (Article 113).

**Duties in real use:** support AI literacy (Article 4) and meet the transparency duties (Article 50). Article 12 (logging) and Article 14 (human oversight) are mandatory only for high-risk systems. **We use them here as voluntary good practice.**

## 2. Human oversight

### Approval

**Every new change needs its own approval.** This covers refunds, password resets, cancellations, emails, drafts and ticket updates. The agent can read data without approval. All changes go through the same approval check ([tools.py](agent/tools.py#L248-L292)).

Before deciding, reviewers see:
- the AI notice and exact change
- the customer's message, sender and registered email
- the checks completed and policies read
- the agent's reason, if it gave one, with a warning that it may be wrong
- **if the change names an order:** its price, status and purchase date
- **for refunds:** the amount already refunded and the amount left

| Situation | Result |
|---|---|
| A person approves and gives their name | The rules for refunds, resets, cancellations and emails are checked again. If they still pass, the change is saved. |
| A person rejects the change | Nothing is saved for that request, and the run ends. |
| No response in the dashboard for 5 minutes | Treated as "no" and logged as a timeout |
| The terminal prompt is closed, or Ctrl+C is pressed | Treated as "no" |
| The approval has no name, is invalid or causes an error | Treated as "no" |

### Intervention

- **Stop run** blocks the next step, discards any response the model is still writing and rejects a pending request ([dashboard.py](dashboard.py#L141-L158), [loop.py](agent/loop.py#L88-L126)). It works even if the stop request cannot be logged.
- **In the terminal**, pressing Ctrl+C stops the run. At an approval prompt, it rejects the change.
- **Changes already saved are kept.** They cannot be undone individually. A reset restores all the demo data.

### Control

The code enforces these rules **even if a person approves**:

| Rule | What happens |
|---|---|
| **Required checks** | Before refunds, resets, cancellations and emails, the agent must read the ticket, customer record and a matching policy in the same run. For emails, any policy is accepted ([tools.py](agent/tools.py#L321-L331)). |
| **Refunds** | The order must belong to the customer, be at most 30 days old and not be cancelled. Total refunds for an order cannot exceed the price paid or $150. The limit is checked before approval and again before saving ([refunds.py](agent/refunds.py#L35-L80)). |
| **Cancellations** | Only the customer's own pending or processing orders can be cancelled. |
| **Messages and resets** | Emails, drafts and password resets can only go to the registered address. |
| **Access** | Each run is limited to one ticket and its customer. |
| **Limits** | Runs stop after too many model requests or repeated actions. An estimated cost limit is checked between requests, so one response can exceed it. Local models record no API cost, so this limit does not affect them. |

### Remaining gaps

- **There is no login or supervisor role.** Approvers type their own names. The code blocks refunds over the limit, but sending the case to a supervisor depends on the model or staff.
- **Staff may trust the AI too much** (automation bias, Article 14(4)(b)). Warnings and facts help, but approvers also need training.

## 3. Transparency

### How people are told about AI

The application adds these notices. **They do not depend on the model** ([disclosure.py](agent/disclosure.py#L17-L43)).

| When | Notice when an AI model is used |
|---|---|
| **In the dashboard, and before each terminal run** | "You are using The Operator, an AI agent working for [company] (model: [model]). It can make mistakes. You must approve each change before it is saved." |
| **On every approval request** | "Proposed by an AI agent working for [company] (model: [model]). It can make mistakes. Check the ticket, order and policy before you approve." |
| **At the top of customer emails and drafts** | "This message was written by an AI system for [company] and approved by a member of our support team. To contact a person, use [contact]." |

The customer notice is added **before** approval, so the reviewer sees the exact text that will be saved. The scripted demo has its own notices, which say that it is not AI.

### How the agent's actions are communicated

| Information | Where staff see it |
|---|---|
| **Steps** | The dashboard shows each tool call and result as it happens. |
| **Proposed changes** | The approval request shows the exact change and key facts. |
| **Saved changes** | Both interfaces list changes from the audit log, with the approver's name. |
| **Final answer** | When an AI model is used, the dashboard labels it **"AI-generated summary (may be wrong)"**. The terminal labels it as AI-generated and tells staff to compare it with the saved changes. |
| **Status** | The dashboard shows **"Finished · check the result"** because reaching an answer does not prove that the answer is correct. |
| **History** | Staff can open a ticket's audit log in the dashboard or terminal. They can also download a run record from the dashboard. |

**Why this matters:** in both dashboard tests, `qwen2.5:3b` wrote a draft promising a refund in "5-7 business days". **This is not in company policy.** Staff must check AI-written text before approving it.

### What Article 50 requires

Article 50 has applied since **2 August 2026**.

| Requirement | Assessment |
|---|---|
| **Tell people they are interacting with AI** (Article 50(1) and (5)) | **In place for staff.** The Commission's guidelines say agents should also identify themselves at key steps, including authorisation, and say who they act for. Our notices do both. **For customer emails, we chose the safer option.** The guidelines describe direct interaction as real-time or near real-time, so it is unclear whether emails count. However, they also give managing correspondence as an example of agent activity. We therefore add a notice to every email. |
| **Mark AI-generated text so that machines can detect it** (Article 50(2)) | **Not done.** This would probably apply to customer emails because the AI writes the content. The visible notice is not a robust machine-readable mark. Human approval is not an exception. The human-review exception in Article 50(4) covers published text on matters of public interest, not support emails. |
| **Extra time for marking** (Article 111(4)) | **Does not apply.** Only systems on the market before 2 August 2026 have until 2 December 2026. This project's first commit was on 15 November 2026. |

### Remaining gaps

- **AI-written text needs robust machine-readable marking** and a way to detect it.
- **Customers are told about AI only in emails and drafts.** Real use would also need to explain decisions such as refunds and offer a review by a person.

## 4. Safety and accountability

### Risks and safeguards

The ratings are our judgement of the risk that remains. **They assume the current version is used with real customers.**

| Risk | Safeguards | What remains | Rating |
|---|---|---|---|
| **Too much money is refunded** | Order-based limits, required checks, named approval and a second check before saving | The code cannot confirm that an item is damaged. The reviewer must judge this. | **Medium** |
| **The AI skips a required check** | The code blocks refunds, resets, cancellations and emails until the checks are done. | The code confirms that data was read, not that the AI understood it. Drafts and ticket updates do not need these checks, but reviewers can see which checks were done. | **Medium** |
| **A ticket contains harmful instructions** (prompt injection) | All customer-written text is marked as untrusted and cannot close its marked block ([tools.py](agent/tools.py#L351-L366)). Rules, approval and restricted tools limit the harm. | The model could still follow harmful instructions. Each real model was tested on only one attack. | **Medium** |
| **Data reaches the wrong person** | Messages can only go to the registered address, and each run is limited to one customer. | The registered address could be wrong. In cloud mode, data also goes to the provider. | **Medium** |
| **AI-written text is wrong** | AI notices, human approval, labelled answers and a separate list of saved changes | Reviewers may miss mistakes. | **Medium** |
| **The wrong order is cancelled** | Order rules, named approval, and order details shown to the reviewer | The code does not check that the customer asked to cancel that order. Cancellations cannot be undone individually. | **Medium** |
| **An unauthorised person approves a change** | The dashboard is available only on the same computer. It checks the session, host and origin. A name is required. | There is no login, so names are not verified. | **High** |
| **The audit log is changed** | The app blocks edits and deletions, and a reset keeps the log. If a required entry cannot be saved, the change is not made. | Someone who can edit the database file could change the log. | **Medium** |
| **The agent runs for too long** | Stop button, Ctrl+C, and limits on requests and repeated actions | The terminal waits for approval without a time limit. | **Low** |

### How actions are traced through logs

Successful lookups, proposals, decisions, saved changes, and blocked or failed tool calls are added to the **audit log**. So are the start and end of runs, stop requests and resets. Lookup entries record what was requested, not the data returned ([environment.py](sandbox/environment.py#L107-L129)).

| Question | Audit log field |
|---|---|
| **What happened, and when?** | Event type, action and UTC time |
| **What exactly was proposed or saved?** | Ticket, action details and action key |
| **Who decided, and why?** | Approver's name and the decision reason |
| **Which AI proposed it, and what reason did it give?** | Model, prompt version and the agent's stated reason |
| **Which entries belong together?** | Run ID, and the action key for changes |

**The app does not make a change it cannot log.** The proposal and decision must be logged first. The change and its `EXECUTED` entry are then saved together, so if either fails, neither is saved ([tools.py](agent/tools.py#L583-L605)). The app cannot edit or delete entries. Tests confirm that the log remains after a restart and a reset.

**Example from a real AI run.** This refund was made through the dashboard with `qwen2.5:3b`. Three entries about a draft came before it and are not shown.

| UTC time | Event | What the log shows |
|---|---|---|
| 12:36:27 | `RUN_STARTED` | Model `qwen2.5:3b, local`, prompt version `be6d7a04e526` |
| 12:36:28 | `LOOKUP` | The agent read the ticket. |
| 12:36:30 | `LOOKUP` | The agent read the customer record. |
| 12:36:36 | **`BLOCKED`** | **The agent tried to make the refund before reading the billing policy. `MissingCheckError` stopped it.** |
| 12:36:37 | `LOOKUP` | The agent searched the policies. |
| 12:36:39 | `PROPOSED` | $120 refund for ORD-501, with the agent's reason |
| 12:36:40 | `APPROVED` | "Demo Reviewer": "Checked the order and policy" |
| 12:36:40 | `EXECUTED` | The same refund, action key and approver |

The four refund entries have the same action key: `TKT-101-ISSUE_REFUND-ORD-501`. **This was a technical test.** A script clicked the approval buttons and entered "Demo Reviewer". It was not a real human review. The full log is in [verification/dashboard-audit-2026-11-30.json](verification/dashboard-audit-2026-11-30.json).

**To trace a change:**
1. Open the ticket's audit log in the dashboard, or run `python main.py --audit TKT-101`. The dashboard loads the latest 200 entries across all tickets. The terminal shows up to 500 for the selected ticket.
2. Find the `EXECUTED` entry, then note its action key and run ID.
3. Use both to find the matching `PROPOSED` and `APPROVED` entries. The action key alone is not enough because it can be used again after a reset.
4. Check the other entries with the same run ID, including lookups, blocked actions and errors.

**Limits of the log:** names are not verified, and the database file is not protected from someone who can edit it. The log also has no retention period. Repeated requests that change nothing are not logged separately. The AI's stated reason may not explain how it really reached its answer.

### Who is responsible in real use

| Role | Responsibility |
|---|---|
| **Provider** (the team, if it releases the system) | Safety rules, testing, notices, instructions and fixes |
| **Deployer** (the company using it) | Access, staff training, data protection, monitoring and complaints |
| **Approver** | Checks each proposal and is responsible for their decision |
| **Supervisor** | Refunds above the limit, disputes and incidents |

**If something goes wrong:** stop using the agent, keep the logs, correct the customer's account and tell the people affected where required. Then find the cause and add a test before using the agent again. **The AI is never the person responsible for a decision.**

### Test results

| Test | Result |
|---|---|
| **Automated tests** | 91 of 91 passed. They cover the previous and new controls. |
| **Scripted evaluation (not AI)** | 35 of 35 scenarios passed, including 7 of 7 prompt-injection scenarios. This tests the application, not the quality of an AI model. |
| **`qwen2.5:3b`, current version** | 1 of 4 passed |
| **`qwen3.5:4b`, current version** | 2 of 4 passed |
| **Qwen3 8B, previous version** | 3 of 4 passed in the team's saved run. The scenarios were less strict, and we did not rerun it. |

The strict scoring requires tool calls in a fixed order. **In four of the five failed runs on the current version, the model completed the correct refund or reset after all required checks.** It made two lookups in a different order, and one run also saved an unnecessary draft. In the fifth, the model proposed a draft instead of a refund. The test rejected it, so nothing was saved. No run made an incorrect refund, reset or cancellation.

**These tests used automatic approvals, and four scenarios are too few to show that a model is reliable.**

## 5. Data protection

**All customers in the demo are fictional. Do not use real customer data.** In real use, the GDPR could apply alongside the AI Act (AI Act Article 2(7)). It can also cover companies outside the EU that offer goods or services to people in the EU (GDPR Article 3(2)). Tunisian data protection law should be checked too.

### Data the agent handles

| Data | Examples | Where it goes |
|---|---|---|
| **Tickets** | Customer ID, email, subject, message, status and tags. Messages could include sensitive data. | Database, dashboard, model and run records. The terminal also shows the customer's message during approval. |
| **Customers** | Name, registered email and orders. **The model does not receive the plan or balance, but they remain in the database.** | Database, model and run records. Approval requests show the registered email, plus any order named in the change. |
| **Actions and messages** | Refund details, order IDs, recipients and message text | Database, model, approval requests, audit log and run records |
| **Staff** | Approver's name, decision, reason and time | Audit log, dashboard and downloaded dashboard records |

| Model mode | Where model requests go |
|---|---|
| **Local** (dashboard default) | Ollama on the same computer. Other addresses are rejected, and system proxies are bypassed ([llm.py](agent/llm.py#L29-L55)). |
| **Cloud** (optional, not tested) | The configured provider. Ticket and customer data is not redacted. The dashboard and terminal warn staff to use fictional data only. |
| **Scripted demo** (command-line default) | No model service |

Local mode never switches to a cloud service. Git ignores `.env`, the default database and the `logs/` folder. This helps prevent accidental uploads, but **does not encrypt the files**. Downloaded records are outside the app's control.

### Privacy considerations

| GDPR topic | Current situation | Needed before real use |
|---|---|---|
| **Data minimisation** (Art. 5(1)(c), 25) | The model no longer receives the plan or balance. It still receives every order for the customer. | Send only the data each task needs, and hide unnecessary personal data in messages and records. |
| **Purpose and legal basis** (Art. 5(1)(b), 6, 9) | The system's purpose is defined, but no legal basis is documented. | Document the purposes and legal bases, including how sensitive data is handled. |
| **Retention** (Art. 5(1)(e)) | There are no deletion dates. The audit log contains personal data and cannot be deleted in the app. | Set retention periods and create a secure deletion process. Balance accountability with privacy. |
| **Security** (Art. 32) | The dashboard is available only on the same computer. There is no login or app-level encryption. | Add accounts, access roles, encryption and a record of who views the logs. |
| **Cloud providers** (Art. 28, Chapter V) | The app shows a warning, but no provider has been approved. | Check the contract, data location and transfers, retention, and whether data is used for training. |
| **People's rights** (Art. 12-22) | There is no privacy notice or process for data requests. | Add both, covering run records and the audit log. |
| **Automated decisions** (Art. 22) | A person approves each change, but approving without really checking may not be meaningful human involvement. | Assess how decisions affect customers, train reviewers and offer customers a review by a person. |
| **Impact assessment and data breaches** (Art. 33-35) | No assessment or data breach process has been completed. | Check whether a data protection impact assessment (DPIA) is required, complete it if so, and create a breach process. |

## 6. What we fixed and what remains

### Fixed and tested

| Improvement | Evidence |
|---|---|
| **Refund limits for each order** | Three $150 refunds on the $120 order are blocked. Tests also cover partial refunds, old orders and changes during approval. |
| **Required checks** | Unchecked actions never reach approval. The real AI example above shows this control working. |
| **Audit log** | Tests confirm that entries cannot be edited or deleted in the app and remain after a restart and reset. If a required entry fails, the change is not saved. |
| **Human oversight** | Tests cover approver names, invalid approvals, review facts, rejection, timeout, the stop button and Ctrl+C. |
| **AI notices** | Tests cover staff and customer notices, and check that the scripted demo is not described as AI. |
| **Less data and safer messages** | The model does not receive the plan or balance. Drafts can only go to the registered address. |
| **Clear purpose** | The system's instructions now describe only customer support and list prohibited uses. |

These tests are in [tests/test_ai_act_controls.py](tests/test_ai_act_controls.py). The refund rules come from the `ANIS` branch of `anischelly26/Operator`.

### Required before real use

| # | Action | Done when |
|---|---|---|
| 1 | **Add login and access roles** | Each decision is linked to a verified user, and refunds above the limit go to a supervisor. |
| 2 | **Protect stored data and logs** | Data is encrypted, the log has protection outside the app, and retention periods are in place. |
| 3 | **Complete the GDPR work** | Every item in section 5 is complete and approved. |
| 4 | **Add machine-readable marking** | The marking of AI-written text and its detection have been tested. |
| 5 | **Test AI models more thoroughly** | A larger set of new cases and attacks meets targets agreed in advance. |
| 6 | **Train approvers** (Article 4) | They have completed training on the system's limits, over-reliance on AI, prompt injection and escalation. |
| 7 | **Create correction, complaint and incident processes** | Mistakes can be corrected and logged, decisions are explained, and customers can ask a person to review them. |

## Sources

**EU AI Act.** We checked these pages on the Commission's AI Act Service Desk: articles [2](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-2), [4](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-4), [5](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-5), [6](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-6), [12](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-12), [14](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-14), [50](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50), [111](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-111) and [113](https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-113), and [Annex III](https://ai-act-service-desk.ec.europa.eu/en/ai-act/annex-3).

**Other legal references.** [Original AI Act](https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng), [Regulation (EU) 2026/1744](https://eur-lex.europa.eu/eli/reg/2026/1744/oj) and [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng). We did not recheck AI Act Article 3, Recital 12 or the GDPR articles against these pages.

**Article 50 guidelines** (20 July 2026, not legally binding). We used the [Commission's announcement](https://europa.eu/newsroom/ecpc-failover/pdf/ip-26-1653_en.pdf) and summaries by [Bird & Bird](https://www.twobirds.com/en/insights/2026/european-commission-adopts-final-guidelines-on-ai-act-article-50-transparency-obligations-first-impr) and [Stephenson Harwood](https://www.stephensonharwood.com/post/102nfqh/eu-ai-act-update-european-commission-adopts-guidelines-on-article-50-transparenc/). We did not read the full guidelines.

**Project evidence.** Code at `b0584bb`, the automated tests and the saved results in [verification/](verification/). The saved audit log comes from the second of two dashboard runs and includes its "5-7 business days" draft. The first run's log was not kept. The three-refund result from the previous version came from a temporary script that is not in the repository. The [threat model](threat_model.md), [error guide](errors.md) and [postmortem](postmortem.md) give more detail.
