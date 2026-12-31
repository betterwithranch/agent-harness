import json
import time
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

# The results name the grader model only when `--judge-model` was passed.
DEFAULT_GRADER_MODEL = "haiku"
DELTA_TEMPORALITY = 1
SEND_TIMEOUT_SECONDS = 10


@dataclass(frozen=True)
class GraderCost:
    usd: float
    model: str

    @classmethod
    def from_results(cls, path: Path) -> "GraderCost":
        results = json.loads(path.read_text(encoding="utf-8"))
        runs = [run for case in results["cases"] for arm in case["arms"].values() for run in arm]
        return cls(
            usd=sum(run["judgeCostUsd"] for run in runs),
            model=results["suite"].get("judgeModel", DEFAULT_GRADER_MODEL),
        )

    def send(self, endpoint: str, headers: str) -> None:
        request = urllib.request.Request(
            f"{endpoint.rstrip('/')}/v1/metrics",
            data=json.dumps(self._to_otlp()).encode(),
            headers={**_parse_headers(headers), "Content-Type": "application/json"},
        )
        urllib.request.urlopen(request, timeout=SEND_TIMEOUT_SECONDS).close()

    def _to_otlp(self) -> dict[str, object]:
        now = str(time.time_ns())
        data_point = {
            "asDouble": self.usd,
            "startTimeUnixNano": now,
            "timeUnixNano": now,
            "attributes": _to_otlp_attributes(
                {"model": self.model, "query_source": "plugin_eval_grader"}
            ),
        }
        metric = {
            "name": "claude_code.cost.usage",
            "unit": "USD",
            "sum": {
                "aggregationTemporality": DELTA_TEMPORALITY,
                "isMonotonic": True,
                "dataPoints": [data_point],
            },
        }
        resource = {"attributes": _to_otlp_attributes({"service.name": "claude-code"})}
        return {
            "resourceMetrics": [{"resource": resource, "scopeMetrics": [{"metrics": [metric]}]}]
        }


def _parse_headers(headers: str) -> dict[str, str]:
    pairs = (header.partition("=") for header in headers.split(","))
    return {name.strip(): unquote(value.strip()) for name, _, value in pairs}


def _to_otlp_attributes(attributes: Mapping[str, str]) -> list[dict[str, object]]:
    return [{"key": key, "value": {"stringValue": value}} for key, value in attributes.items()]
