import textwrap

from report import Report


def test_added_reports_join_their_reasons():
    report = Report(reasons=["first"])

    report.add(Report(reasons=["second"]))

    reason = textwrap.dedent("""\
        first

        second""")
    assert report.output("Stop") == {"decision": "block", "reason": reason}
