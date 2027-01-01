import json
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from urllib.parse import unquote

SEND_TIMEOUT_SECONDS = 10


@dataclass(frozen=True)
class TelemetryDestination:
    endpoint: str
    headers: str

    @classmethod
    def from_environ(cls, environ: Mapping[str, str]) -> "TelemetryDestination | None":
        endpoint = environ.get("EVAL_OTEL_EXPORTER_OTLP_ENDPOINT")
        headers = environ.get("EVAL_OTEL_EXPORTER_OTLP_HEADERS")
        return cls(endpoint, headers) if endpoint and headers else None

    def to_claude_code_variables(self) -> dict[str, str]:
        return {
            "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
            "OTEL_METRICS_EXPORTER": "otlp",
            "OTEL_LOGS_EXPORTER": "otlp",
            "OTEL_EXPORTER_OTLP_PROTOCOL": "http/protobuf",
            "OTEL_EXPORTER_OTLP_ENDPOINT": self.endpoint,
            "OTEL_EXPORTER_OTLP_HEADERS": self.headers,
        }

    def send_metrics(self, metrics: Mapping[str, object]) -> None:
        request = urllib.request.Request(
            f"{self.endpoint.rstrip('/')}/v1/metrics",
            data=json.dumps(metrics).encode(),
            headers={**self._parsed_headers, "Content-Type": "application/json"},
        )
        urllib.request.urlopen(request, timeout=SEND_TIMEOUT_SECONDS).close()

    @property
    def _parsed_headers(self) -> dict[str, str]:
        pairs = (header.partition("=") for header in self.headers.split(","))
        return {name.strip(): unquote(value.strip()) for name, _, value in pairs}
