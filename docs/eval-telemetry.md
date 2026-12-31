# Eval telemetry

Claude Code doesn't pass `OTEL_*` variables to the commands it runs, and `claude plugin eval`
drops them too, so eval runs report no usage. In a cloud session, the plugin writes the
telemetry settings to `/etc/claude-code/managed-settings.json`, which eval runs do load.

Set both variables in the cloud environment. Without them the plugin writes nothing.

| Variable | Value |
|---|---|
| `EVAL_OTEL_EXPORTER_OTLP_ENDPOINT` | The value of `OTEL_EXPORTER_OTLP_ENDPOINT` |
| `EVAL_OTEL_EXPORTER_OTLP_HEADERS` | The value of `OTEL_EXPORTER_OTLP_HEADERS` |

LLM graders run inside `claude plugin eval` itself, which reports nothing. So the plugin also puts
[`stand_ins/claude`](../stand_ins/claude) first on the `PATH` of Bash commands. It runs
`claude plugin eval` through a script that sends the eval's grader cost when it ends, and passes
every other command to the real `claude`. The cost is a `claude_code.cost.usage` metric whose
`query_source` is `plugin_eval_grader`.

Metrics and logs are sent as OTLP over `http/protobuf`.

## Limits

- Grader cost has no token counts. Its `model` is what `--judge-model` was, or `haiku` without it.
- Grader cost is missed when `claude` is called by its path, when `PATH` is reset, when
  `--report` puts the report outside the results directory, and when a published eval prints no
  `Report:` line. The last two print a message.
- Eval usage has no `ccr.session.id`, so it can't be traced to the session that ran the eval.
- The headers, including any token, are stored in that file in the session's container. Only
  the user that Claude Code runs as can read it.
- The settings apply to every Claude Code process in the container, the session included.
- Nothing is written outside cloud sessions.
