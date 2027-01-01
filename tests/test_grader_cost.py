import json

import pytest

from grader_cost import GraderCost


@pytest.fixture
def write_results(tmp_path):
    def write(suite, *judge_costs_by_arm):
        arms = {
            f"arm-{number}": [{"judgeCostUsd": cost} for cost in costs]
            for number, costs in enumerate(judge_costs_by_arm)
        }
        path = tmp_path / "aggregate-result.json"
        path.write_text(json.dumps({"suite": suite, "cases": [{"arms": arms}, {"arms": arms}]}))
        return path

    return write


def test_adds_up_the_grader_cost_of_every_run_in_every_arm_and_case(write_results):
    path = write_results({}, [0.25, 0.5], [1.0])

    assert GraderCost.from_results(path).usd == 3.5


@pytest.mark.parametrize(
    ("suite", "model_attributes"),
    [
        ({"judgeModel": "sonnet"}, [{"key": "model", "value": {"stringValue": "sonnet"}}]),
        ({}, []),
    ],
)
def test_reports_the_grader_model_only_when_the_results_name_it(
    write_results, suite, model_attributes
):
    metrics = GraderCost.from_results(write_results(suite, [0.25])).to_otlp_metrics()

    [metric] = metrics["resourceMetrics"][0]["scopeMetrics"][0]["metrics"]
    [data_point] = metric["sum"]["dataPoints"]
    assert [a for a in data_point["attributes"] if a["key"] == "model"] == model_attributes
