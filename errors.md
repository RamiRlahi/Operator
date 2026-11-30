# Error taxonomy

| Condition | Agent behaviour | Evidence |
|---|---|---|
| Bad arguments or malformed output | Reject invalid input without a side effect. Supply a format or validation observation and consume one model attempt. | SCN-025 and `tests/test_error_recovery.py` |
| Empty result | A missing ticket ends with a lookup message. An empty knowledge-base result can trigger a broader search. | SCN-014 and SCN-028 |
| Unknown tool | Return an error listing registered tools. Dispatch only allowlisted functions. | `test_error_class_wrong_tool` |
| Policy or security violation | Reject invalid refunds, ineligible orders, wrong recipients and cross-ticket requests before a write. | `test_invalid_operational_action_stops_before_approval` |
| Refund limit reached | Block the refund if the order belongs to another customer, is too old or is cancelled, or if total refunds would exceed the price paid or $150. The limit is checked again after approval. | `tests/test_ai_act_controls.py` (refund limits) |
| Required check missing | Return `MissingCheckError` with the missing lookups. The model can make them and try again. The action never reaches approval until they are complete. | SCN-029 and `test_actions_without_checks_never_reach_approval` |
| Audit log unavailable | Do not start the run, return looked-up data or save a change. If only the final entry fails, earlier changes are kept, and the run is marked `FAILED`. | `test_nothing_is_saved_if_an_audit_entry_fails` and `test_run_and_lookup_need_a_working_audit_log` |
| Tool unavailable or timeout | Return a typed, concise error. The offline model retries transient ticket reads within the attempt bound. | SCN-029 |
| Human refuses, closes input or does not respond | End the run as `HUMAN_REJECTED`. The refused write has no effect. An earlier approved write remains committed. The audit log records a timeout separately from a rejection. | SCN-026, `tests/test_checkpoint.py` and `test_rejections_and_timeouts_are_recorded_separately` |
| Approval is invalid or has no name | Treat it as a rejection. | `test_invalid_approvals_are_rejected` |
| Human stops the run | End as `STOPPED_BY_USER` before the next step. Ignore any model response still being written and reject a pending request. Earlier approved writes remain committed. | Stop tests in `tests/test_ai_act_controls.py` |
| Duplicate or partial write | Use an idempotency key and a transaction for operational actions. A failure rolls back the row and associated side effect together. Use the same key to retry an approved operation. | SCN-027 and `tests/test_idempotency.py` |
| Repeated steps or resource limit | Count attempts before every request. Stop on a repeating action, the hard attempt bound or the estimated spend threshold. | SCN-031 to SCN-035 and `tests/test_stopping_condition.py` |
| Provider failure | Return a concise failure status. SDK retries are disabled. | `tests/test_live_configuration.py` verifies provider configuration using a mock transport. |

The offline run recovers from three deliberately injected faults. The refusal, repeated write and stop-rule cases are measured separately from that recovery fraction.
