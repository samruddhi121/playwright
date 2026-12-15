import csv
import os

from openpyxl import Workbook, load_workbook
import pytest

from tools.generate_combined_report import (
    _overall_status,
    _quality_gate_exit_code,
    _read_jmeter,
)
from utils.helper import generate_unique_person
from utils.test_data import (
    USERS,
    get_admin_credentials,
    get_centre_admin_credentials,
    load_local_env,
)
from utils.trainee_excel import build_bulk_trainees, prepare_trainee_excel


pytestmark = pytest.mark.reports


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


def test_generate_unique_person_produces_valid_unique_fields():
    first = generate_unique_person("Smoke", email_domain="yopmail.com")
    second = generate_unique_person("Smoke", email_domain="yopmail.com")

    assert first["email"] != second["email"]
    assert first["email"].endswith("@yopmail.com")
    assert len(first["mobile"]) == 10
    assert first["mobile"].startswith("9")
    assert first["mobile"].isdigit()


def test_prepare_trainee_excel_preserves_joining_codes(tmp_path):
    template_path = tmp_path / "template.xlsx"
    output_path = tmp_path / "upload.xlsx"

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Upload Trainee"
    sheet.cell(row=1, column=1).value = "Joining Code"
    sheet.cell(row=2, column=1).value = "CODE-001"
    sheet.cell(row=3, column=1).value = "CODE-002"
    workbook.save(template_path)

    trainees = build_bulk_trainees(2, search_prefix="UnitTest")
    saved = prepare_trainee_excel(
        str(template_path),
        str(output_path),
        trainees=trainees,
    )

    loaded = load_workbook(saved)["Upload Trainee"]
    assert loaded.cell(row=2, column=1).value == "CODE-001"
    assert loaded.cell(row=3, column=1).value == "CODE-002"
    assert loaded.cell(row=2, column=3).value == trainees[0]["first_name"]
    assert loaded.cell(row=3, column=7).value == trainees[1]["email"]


def test_missing_centre_admin_credentials_raises_value_error(monkeypatch):
    monkeypatch.delenv("PLAYWRIGHT_CENTRE_ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("PLAYWRIGHT_CENTRE_ADMIN_PASSWORD", raising=False)

    with pytest.raises(ValueError, match="PLAYWRIGHT_CENTRE_ADMIN_EMAIL"):
        get_centre_admin_credentials()


def test_admin_credentials_requires_non_empty_values(monkeypatch):
    monkeypatch.setitem(USERS["admin"], "email", "")
    with pytest.raises(ValueError, match="PLAYWRIGHT_ADMIN_EMAIL"):
        get_admin_credentials()


def test_load_local_env_reads_values_without_overriding(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        '# comment\nPLAYWRIGHT_TEST_A="alpha"\nPLAYWRIGHT_TEST_B=beta\n',
        encoding="utf-8",
    )
    monkeypatch.delenv("PLAYWRIGHT_TEST_A", raising=False)
    monkeypatch.setenv("PLAYWRIGHT_TEST_B", "existing")

    load_local_env(env_file)

    assert os.environ["PLAYWRIGHT_TEST_A"] == "alpha"
    assert os.environ["PLAYWRIGHT_TEST_B"] == "existing"
