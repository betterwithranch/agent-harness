# Eval telemetry

Claude Code doesn't pass `OTEL_*` variables to the commands it runs, and `claude plugin eval`
drops them too, so eval runs report no usage. In a cloud session, the plugin writes the
telemetry settings to `/etc/claude-code/managed-settings.json`, which eval runs do load.

Set both variables in the cloud environment. Without them the plugin writes nothing.

| Variable | Value |
|---|---|
| `EVAL_OTEL_EXPORTER_OTLP_ENDPOINT` | The value of `OTEL_EXPORTER_OTLP_ENDPOINT` |
| `EVAL_OTEL_EXPORTER_OTLP_HEADERS` | The value of `OTEL_EXPORTER_OTLP_HEADERS` |

Metrics and logs are sent as OTLP over `http/protobuf`.

## Limits

- The usage of LLM graders isn't reported, only that of the agent under test.
- The headers, including any token, are stored in that file in the session's container. Only
  the user that Claude Code runs as can read it.
- The settings apply to every Claude Code process in the container, the session included.
- Nothing is written outside cloud sessions.
