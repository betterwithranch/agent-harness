from telemetry_destination import TelemetryDestination


def test_points_claude_code_at_the_configured_destination():
    destination = TelemetryDestination.from_environ(
        {
            "EVAL_OTEL_EXPORTER_OTLP_ENDPOINT": "https://telemetry.example.com",
            "EVAL_OTEL_EXPORTER_OTLP_HEADERS": "Authorization=example",
        }
    )

    variables = destination.to_claude_code_variables()

    assert variables["OTEL_EXPORTER_OTLP_ENDPOINT"] == "https://telemetry.example.com"
    assert variables["OTEL_EXPORTER_OTLP_HEADERS"] == "Authorization=example"
