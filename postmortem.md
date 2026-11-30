# Postmortem

## The approval gap

The initial checkpoint covered only operational actions. A status update or draft could change SQLite without an approval, and constructing a registry without a handler let high-impact actions bypass the gate too. We factored the approval check into one tool method and verified that each write waits for explicit approval. The demo now shows what happens if an operator approves a refund and then declines the status update. SQLite retains the first operation because each proposal is approved separately.

## The false pass

An invoice-copy ticket ended with a success status despite having credited a $120 sandbox refund. The simulator defaulted to a refund, and the evaluator trusted the final status. We changed the simulator to base operational writes on ticket intent and made the runner check SQLite. The invoice case now expects zero committed actions. The refund, reset and cancellation cases check their action type and key payload values.

## Failure recovery and stopping

The early recovery fixtures only mentioned the error in natural language. The benchmark now injects an invalid read, empty policy search and timeout and verifies that each failure appeared in the trace. We also discovered that a cycle can consume a model response without adding a tool step, so we count model attempts separately. The spend threshold remains an estimate checked between calls. The maximum number of live attempts is the hard limit.

## Provider usage

We removed a startup ping that used an API request before the task began. The default run is offline, and the live adapter requires explicit settings. Its request construction was verified with a mock transport. Live Bloomi routing, quotas and model behaviour depend on the verified course configuration and were not measured.

## What the figures still leave open

Offline success measures the seeded scenarios and their declared assertions. Extra tool calls lower the trajectory score, and some fixtures allow more than one valid way to progress. The offline simulator's injection results do not establish how a live model responds. A small live spot-check and a fuller argument-level benchmark would provide the next evidence.


## Real-model integration, 29 November 2026

The scripted mock hid incomplete tool documentation. Initial Qwen3 8B evaluation passed only 2/4 cases: the model guessed action names and payload fields, used full sentences against substring search, and wrote unnecessary drafts. Adding explicit tool contracts and workflow guidance improved the same limited set to 3/4, without weakening the evaluator. The rejection case still fails call ordering while the approval gate safely prevents writes. These are development-set results, not an independent holdout.

The screenshot-transcribed teacher key was rejected twice by OpenAI model listing, including one corrected transcription. We made no cloud completion calls and selected the already-installed local model instead. This does not prove the teacher's original text key is invalid. Bloomi's old project tasks were left alone.

A new transport test initially used Mock for a context manager; replacing it with MagicMock fixed the test fixture. All 42 tests then passed. A subset-evaluation denominator was corrected to use the selected scenarios rather than all 35. Non-success CLI termination now returns a nonzero exit code. No human approval was bypassed in the interactive application; evaluation decisions are explicitly simulated in temporary databases.

## EU AI Act review, 30 November 2026

**The refund limit did not protect an order.** The $150 limit applied to each action. By changing the action key, we approved three $150 refunds on one $120 order. The customer's balance rose from $45.50 to $495.50. Approval did not prevent this because the reviewer could not see the order price or earlier refunds. Refunds now have a total limit for each order. The limit is checked before and after approval, and reviewers can see it. The rules come from the `ANIS` branch of `anischelly26/Operator`.

**A passing test hid missing checks.** In SCN-029, Qwen3 8B said it would check the policy, then proposed a password reset without checking the policy or customer record. The scenario passed because it did not require those lookups. The code now requires them, and so does the scenario. We learned that an important rule must be enforced in code and checked by a test. A prompt is not enough.

**Approval decisions were lost.** The terminal and dashboard kept decisions in memory, and a reset deleted the action records. Decisions, names and reasons are now saved in an audit log that survives restarts and resets. Each change and its `EXECUTED` entry are saved together. If the log fails, the change is not saved.

**Stopping had a timing problem.** In the first version of the stop button, the log could show that a run had finished before it showed the stop request. A dashboard test found this. The app now blocks the next step, logs the request, and then releases any pending approval. If logging fails, the run still stops.

**Customer text could look like a tool error.** If a customer's message contained `Error:`, reading the ticket was treated as a failure. The code now checks only the start of a tool's result.

**We kept the strict scoring.** With the current code, `qwen2.5:3b` passed 1 of 4 scenarios and `qwen3.5:4b` passed 2 of 4. Four of the five failures completed the correct action after all required checks, but made two lookups in a different order. We did not change the scoring after seeing these results. In both dashboard checks, `qwen2.5:3b` also promised the refund in "5-7 business days", which is not in company policy. In the saved check, it first tried to make the refund without reading the policy, and the new control blocked it. Approved text still needs careful checking.

**Still open:** login, verified approver names, encryption, retention periods, robust machine-readable marking, a process for correcting individual actions, and more testing with real models.
