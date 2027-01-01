# Eval telemetry

Claude Code doesn't pass `OTEL_*` variables to the commands it runs, and `claude plugin eval`
drops them too, so eval runs report no usage. In a cloud session, the plugin writes the
telemetry settings to `/etc/claude-code/managed-settings.d/agent-harness.json`, which the agent
running each eval case loads.

Set both variables in the cloud environment. Without them the plugin writes nothing. Eval runs
also need `CLAUDE_CODE_ENABLE_TELEMETRY=1` there, which Claude Code does pass on.

| Variable | Value |
|---|---|
| `EVAL_OTEL_EXPORTER_OTLP_ENDPOINT` | The value of `OTEL_EXPORTER_OTLP_ENDPOINT` |
| `EVAL_OTEL_EXPORTER_OTLP_HEADERS` | The value of `OTEL_EXPORTER_OTLP_HEADERS` |

Metrics and logs are sent as OTLP over `http/protobuf`.

## Limits

- LLM graders aren't reported. They run inside `claude plugin eval` itself, which sends no
  telemetry. Their cost is in each eval's `aggregate-result.json`, as `judgeCostUsd`.
- Nothing labels the usage as an eval. It has no `ccr.session.id`, so it can't be traced to the
  session that ran the eval.
- The headers, including any token, are stored in that file in the session's container. Only
  the user that Claude Code runs as can read it.
- The settings apply to every Claude Code process in the container, the session included.
- Nothing is written outside cloud sessions.
