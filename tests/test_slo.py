import io
import json

import pytest

from due_soon import cli
from due_soon.core.slo import SloReport, describe, measure, percentile


def request(path="/v1/deadlines", status=200, duration_ms=10.0):
    record = {"level": "INFO", "message": "request", "method": "GET", "path": path}
    return json.dumps(record | {"status": status, "duration_ms": duration_ms})


def test_only_api_requests_are_counted():
    lines = [
        request(duration_ms=12),
        request(status=503, duration_ms=40),
        request(path="/v1/health"),  # health checks do not count
        request(path="/now"),  # pages do not count
        json.dumps({"message": "database check failed"}),
        "INFO:     Started server process [1]",
        "[1, 2, 3]",
    ]

    report = measure(lines)

    assert (report.requests, report.server_errors) == (2, 1)
    assert report.availability == 0.5
    assert report.latency_ms == 40


def test_percentile_uses_the_nearest_rank():
    values = [float(v) for v in range(1, 101)]

    assert percentile(values, 0.95) == 95
    assert percentile([7.0], 0.95) == 7


def test_the_report_says_whether_each_target_is_met():
    good = describe(SloReport(requests=1000, server_errors=2, latency_ms=120))
    bad = describe(SloReport(requests=100, server_errors=2, latency_ms=450))

    assert "Availability: 99.80% (target 99.5%): met" in good
    assert "120.0 ms (target 300 ms): met" in good
    assert "Availability: 98.00% (target 99.5%): missed" in bad
    assert "450.0 ms (target 300 ms): missed" in bad
    assert describe(SloReport(requests=0, server_errors=0, latency_ms=None)) == (
        "No API requests in these logs."
    )


def test_empty_report_has_no_verdicts():
    report = SloReport(requests=0, server_errors=0, latency_ms=None)

    assert (report.availability, report.availability_met, report.latency_met) == (
        None,
        None,
        None,
    )


@pytest.mark.parametrize("from_file", [True, False])
def test_slo_report_command_reads_a_file_or_standard_input(
    tmp_path, monkeypatch, capsys, from_file
):
    logs = "\n".join([request(duration_ms=5), request(duration_ms=8)]) + "\n"
    if from_file:
        path = tmp_path / "api.log"
        path.write_text(logs, encoding="utf-8")
        arguments = ["slo-report", str(path)]
    else:
        monkeypatch.setattr("sys.stdin", io.StringIO(logs))
        arguments = ["slo-report"]

    assert cli.main(arguments) == 0

    output = capsys.readouterr().out
    assert "API requests: 2" in output
    assert "Availability: 100.00%" in output
