from report import Report


def test_blocks_from_several_hooks_are_one_reason():
    report = Report(reasons=["first"])

    report.add(Report(reasons=["second"]))

    assert report.output("Stop") == {"decision": "block", "reason": "first\n\nsecond"}
