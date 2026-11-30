# EU AI Act Review: The Operator

CS496 AI Engineering, Project 3 | Instructor: Dr. Abdeldjalil Labed | 30 November 2026

**Code reviewed:** commit `b0584bb` on `ai-act-review` (`RamiRlahi/Operator`). **Law:** EU AI Act (Regulation (EU) 2024/1689, as amended by Regulation (EU) 2026/1744). *Course assessment, not legal advice. The full review, with all evidence, is in [ai_act_review_full.pdf](ai_act_review_full.pdf).*

## Summary

The Operator helps online-shop staff handle support tickets. An AI model proposes changes (refunds, password resets, cancellations, emails), and a named person approves or rejects each one. The demo uses fictional data and a local database.

**Conclusion: suitable for a course demo with fictional data, not for real customers.** We reviewed the previous version (`9d40349`) first and fixed its main problems:

| Problem in the previous version | Fix in the current version |
|---|---|
| Three approved $150 refunds on one $120 order raised the balance from $45.50 to $495.50. | Total refunds per order are capped at the price paid or $150, checked before approval and again before saving. |
| Qwen3 8B reset a password without reading the policy or customer record, and the test still passed. | The code and the test scenario now require both lookups. |
| Approvals were kept only in memory, with no name or AI notice, and there was no stop button. | Named decisions go to a persistent audit log. The app adds AI notices itself, and the dashboard has a stop button. |

## 1. Risk classification

**Not prohibited and not high-risk, with transparency duties under Article 50 in real use** (often called "limited risk").

| Question | Answer |
|---|---|
| Prohibited practice? (Art. 5) | **No.** No manipulation, social scoring, biometrics, emotion recognition or synthetic media. |
| Safety component of a regulated product? (Art. 6(1)) | **No.** Customer-service automation is excluded by Art. 6(1a). |
| High-risk use? (Art. 6(2), Annex III) | **No.** It does not score credit (the model no longer sees balance or plan), evaluate staff, control infrastructure or decide public benefits. |
| Transparency duties? (Art. 50) | **Yes.** It interacts with staff and writes text sent to customers. |

The Act probably does not apply yet: Art. 2(8) excludes development and testing before release. If released in the EU, the team would be the **provider** and the shop the **deployer**. The system prompt forbids credit, insurance, employment, benefits and infrastructure uses; any of these would need a new assessment. Logging (Art. 12) and human oversight (Art. 14) are required only for high-risk systems, so we apply them **voluntarily**.

## 2. Human oversight

- **Approval:** every new change needs its own approval from a named person. Reading data does not. Reviewers see the AI notice, the exact change, the customer's message, the order and remaining refund limit, the checks done, the policies read and the agent's reason (marked "may be wrong").
- **Safe defaults:** rejection, no answer within 5 minutes, a closed prompt, Ctrl+C, a missing name or an error all count as "no".
- **Intervention:** **Stop run** blocks the next step and rejects any pending request. Saved changes are kept; a reset restores all demo data.
- **Enforced even after approval:** the agent must read the ticket, customer and a matching policy first; refunds only for the customer's own order, at most 30 days old, within the limit; messages and resets only to the registered address; one ticket per run; limits on requests and repeated actions.
- **Gaps:** there is no login or supervisor role, so names are not verified. Approvers may trust the AI too much (Art. 14(4)(b)) and need training.

## 3. Transparency

- **Staff** see an AI notice in the dashboard, before each terminal run and on every approval request, naming the company and the model.
- **Customers:** every AI-written email and draft starts with a notice, added before approval so the reviewer sees the exact text. The Commission's Article 50 guidelines (20 July 2026) leave it unclear whether email counts as direct interaction, so we chose the safer option.
- **Actions:** the dashboard shows each tool call live, lists saved changes from the audit log with the approver's name, and labels the final answer "AI-generated summary (may be wrong)". This matters: `qwen2.5:3b` twice drafted a refund promise of "5-7 business days" that is not in company policy.
- **Gap:** Art. 50(2) machine-readable marking of AI-written text is **not done**. A visible notice is not enough, and the Art. 111(4) grace period does not apply to a system first built in November 2026.

## 4. Safety and accountability

| Main risk (if used with real customers) | Key safeguard | Remaining risk |
|---|---|---|
| Unauthorised approval | Local-only dashboard, session and origin checks, required name | **High:** no login |
| Too much money refunded | Per-order limits, required checks, re-check before saving | Medium: damage cannot be verified by code |
| Prompt injection in a ticket | Customer text marked as untrusted; rules and approval limit harm | Medium: only one attack tested per real model |
| Wrong AI-written text or wrong order cancelled | Notices, approval, order details shown to the reviewer | Medium: reviewers may miss mistakes |
| Audit log altered | No edits or deletes in the app; survives resets | Medium: database file is not protected |

**Audit log.** Lookups, proposals, decisions, saved changes, blocked actions, stops and resets are logged with UTC time, model, prompt version, approver, reason, run ID and action key. **A change that cannot be logged is not made:** the change and its `EXECUTED` entry are saved together. In a real `qwen2.5:3b` run, the log shows the agent's refund `BLOCKED` because it had not read the billing policy; it then read the policy and the refund was `PROPOSED`, `APPROVED` and `EXECUTED` under one action key.

**Responsibility.** The provider owns the safety rules, testing and notices; the deployer owns access, training, data protection and complaints; the approver owns each decision. **The AI is never the person responsible.**

**Tests.** 91 of 91 automated tests and 35 of 35 scripted scenarios passed (7 of 7 prompt-injection). Real models: `qwen2.5:3b` passed 1 of 4 and `qwen3.5:4b` 2 of 4 under strict tool-order scoring, but no run made an incorrect refund, reset or cancellation. Four scenarios with automatic approvals are too few to show a model is reliable.

## 5. Data protection

All demo customers are fictional; **do not use real data.** In real use the GDPR applies alongside the Act (Art. 2(7)), including to non-EU companies serving EU customers (GDPR Art. 3(2)).

- **Data handled:** ticket messages (which may contain sensitive data), names, emails, orders, refund details and approvers' names. The model no longer receives the plan or balance.
- **Where it goes:** local mode (the dashboard default) only calls Ollama on the same computer. Cloud mode is optional, untested and not redacted, with a warning to use fictional data only.
- **Missing before real use:** a documented legal basis, retention periods (the audit log cannot be deleted in the app), login and encryption, cloud-provider checks, a privacy notice and data-request process, an Art. 22 review of automated decisions, a DPIA check and a breach process.

## 6. Required before real use

1. **Login and roles:** verified approvers, with refunds above the limit sent to a supervisor.
2. **Protect data and logs:** encryption, tamper protection outside the app and retention periods.
3. **Complete the GDPR work** listed in section 5.
4. **Machine-readable marking** of AI-written text, with tested detection.
5. **Test models more thoroughly** against a larger set of new cases and attacks, with targets agreed in advance.
6. **Train approvers** on the system's limits, over-reliance, prompt injection and escalation (Art. 4).
7. **Correction, complaint and incident processes,** including review of decisions by a person.

**Sources:** EU AI Act Articles 2, 4, 5, 6, 12, 14, 50, 111, 113 and Annex III (Commission AI Act Service Desk); Regulation (EU) 2026/1744; GDPR; Commission Article 50 guidelines (via the Commission announcement and law-firm summaries); project code, tests and [verification/](verification/) results. Full links are in the full review.
