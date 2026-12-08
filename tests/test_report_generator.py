import csv

from tools.generate_combined_report import (
    _overall_status,
    _quality_gate_exit_code,
    _read_jmeter,
)


def test_skipped_or_missing_suite_makes_report_incomplete():
    assert _overall_status([{"status": "SKIPPED"}]) == "INCOMPLETE"
    assert _overall_status([{"status": "NOT RUN"}]) == "INCOMPLETE"


def test_failed_suite_takes_priority_over_incomplete_suite():
    suites = [{"status": "NOT RUN"}, {"status": "FAILED"}]

    assert _overall_status(suites) == "FAILED"


def test_quality_gate_can_require_all_suites_to_run():
    assert _quality_gate_exit_code("INCOMPLETE", "incomplete") == 1
    assert _quality_gate_exit_code("INCOMPLETE", "failed") == 0
    assert _quality_gate_exit_code("FAILED", "failed") == 1
    assert _quality_gate_exit_code("PASSED", "incomplete") == 0


def test_jmeter_metrics_include_virtual_user_count(tmp_path):
    results_file = tmp_path / "results.jtl"
    rows = [
        {
            "timeStamp": "1000",
            "elapsed": "100",
            "label": "GET login form",
            "responseCode": "200",
            "success": "true",
            "failureMessage": "",
            "threadName": "Thread Group 1-1",
        },
        {
            "timeStamp": "1100",
            "elapsed": "200",
            "label": "GET login form",
            "responseCode": "200",
            "success": "true",
            "failureMessage": "",
            "threadName": "Thread Group 1-2",
        },
        {
            "timeStamp": "1200",
            "elapsed": "20",
            "label": "GET login form-1",
            "responseCode": "200",
            "success": "true",
            "failureMessage": "",
            "threadName": "Thread Group 1-1",
        },
    ]
    with results_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    cases, metrics = _read_jmeter(results_file)

    assert metrics["Samples"] == 2
    assert metrics["Virtual users"] == 2
    assert len(cases) == 1
