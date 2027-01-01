import json
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

# The results name the grader model only when `--judge-model` was passed.
DEFAULT_GRADER_MODEL = "haiku"
DELTA_TEMPORALITY = 1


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

    def to_otlp_metrics(self) -> dict[str, object]:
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


def _to_otlp_attributes(attributes: Mapping[str, str]) -> list[dict[str, object]]:
    return [{"key": key, "value": {"stringValue": value}} for key, value in attributes.items()]
