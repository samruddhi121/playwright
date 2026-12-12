import html
import os
from pathlib import Path
from datetime import datetime

import pytest
from playwright.sync_api import Page
from pages.login_page import LoginPage
from pages.dashboard_page import DashboardPage
from pages.trainee_page import TraineePage
from pages.batch_page import BatchPage
from pages.trainer_page import TrainerPage
from pages.device_page import DevicePage
from pages.centre_registration_page import CentreRegistrationPage
from utils.test_data import BASE_URL, QA_MUTATION_ALLOWED_BASE_URLS, USERS

# Store test results throughout the current pytest session.
test_results = []


def pytest_sessionstart(session):
    """Clear report data before a new pytest run starts."""
    test_results.clear()


def pytest_collection_finish(session):
    """Create an initial report entry for every collected test."""
    has_disallowed_mutation = any(
        item.get_closest_marker("qa_mutation")
        and BASE_URL not in QA_MUTATION_ALLOWED_BASE_URLS
        for item in session.items
    )
    if has_disallowed_mutation:
        raise pytest.UsageError(
            "qa_mutation tests may only run against the approved QA or Preprod "
            "base URLs."
        )

    for item in session.items:
        test_results.append({
            "test_name": item.nodeid,
            "nodeid": item.nodeid,
            "status": "NOT RUN",
            "duration": 0.0,
            "error": "",
        })


def pytest_deselected(items):
    """Mark tests excluded by a pytest selector as deselected."""
    for item in items:
        result = next(
            (entry for entry in test_results if entry["nodeid"] == item.nodeid),
            None,
        )
        if result is None:
            test_results.append({
                "test_name": item.nodeid,
                "nodeid": item.nodeid,
                "status": "DESELECTED",
                "duration": 0.0,
                "error": "",
            })
        else:
            result["status"] = "DESELECTED"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Update report status after setup, test execution, or teardown."""
    outcome = yield
    report = outcome.get_result()

    result = next(
        (entry for entry in test_results if entry["nodeid"] == item.nodeid),
        None,
    )
    if result is None:
        result = {
            "test_name": item.nodeid,
            "nodeid": item.nodeid,
            "status": "NOT RUN",
            "duration": 0.0,
            "error": "",
        }
        test_results.append(result)

    result["duration"] += getattr(report, "duration", 0.0)

    if report.when == "teardown" and report.outcome == "passed":
        return

    if report.outcome == "failed":
        result["status"] = "FAILED"
        result["error"] = str(report.longrepr)
    elif report.outcome == "skipped":
        if result["status"] != "FAILED":
            result["status"] = "SKIPPED"
        result["error"] = str(report.longrepr)
    elif report.when == "call" and result["status"] == "NOT RUN":
        result["status"] = "PASSED"
def pytest_addoption(parser):
    parser.addoption(
        "--trainee-count",
        action="store",
        default="2",
        help="Number of trainees for bulk upload"
    )

@pytest.fixture(scope="session")
def browser_type_launch_args():
    return {
        "headless": False,
        "args": ["--start-maximized"],
    }


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {
        **browser_context_args,
        "no_viewport": True,
    }


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    return LoginPage(page)


@pytest.fixture
def dashboard_page(page: Page) -> DashboardPage:
    return DashboardPage(page)


@pytest.fixture
def trainee_page(page: Page) -> TraineePage:
    return TraineePage(page)


@pytest.fixture
def batch_page(page: Page) -> BatchPage:
    return BatchPage(page)

@pytest.fixture
def trainer_page(page: Page) -> TrainerPage:
    return TrainerPage(page)

@pytest.fixture
def centre_registration_page(page: Page) -> CentreRegistrationPage:
    return CentreRegistrationPage(page)

@pytest.fixture
def centre_admin_page(page: Page) -> Page:
    email = os.getenv("PLAYWRIGHT_CENTRE_ADMIN_EMAIL", "").strip()
    password = os.getenv("PLAYWRIGHT_CENTRE_ADMIN_PASSWORD", "")
    if not email or not password:
        pytest.fail(
            "Set PLAYWRIGHT_CENTRE_ADMIN_EMAIL and "
            "PLAYWRIGHT_CENTRE_ADMIN_PASSWORD for centre-admin tests."
        )

    login_page = LoginPage(page)
    login_page.goto()
    login_page.login(email, password, remember_me=False)
    return page


@pytest.fixture
def active_centre_device_serial(centre_admin_page: Page) -> str:
    return DevicePage(centre_admin_page).create_active_master_device()


@pytest.fixture
def logged_in_page(page: Page) -> Page:
    """Returns a page already logged in as admin."""
    lp = LoginPage(page)
    lp.goto()
    lp.login(USERS["admin"]["email"], USERS["admin"]["password"])
    return page


def pytest_sessionfinish(session, exitstatus):
    """Generate the HTML report and console summary after the test run."""
    report_folder = Path("reports")
    report_folder.mkdir(exist_ok=True)

    report_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report_file_time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    total = len(test_results)
    passed = sum(1 for result in test_results if result["status"] == "PASSED")
    failed = sum(1 for result in test_results if result["status"] == "FAILED")
    skipped = sum(1 for result in test_results if result["status"] == "SKIPPED")
    not_run = sum(1 for result in test_results if result["status"] == "NOT RUN")
    deselected = sum(1 for result in test_results if result["status"] == "DESELECTED")

    overall_status = "PASSED" if failed == 0 and not_run == 0 else "FAILED"

    rows = ""

    for result in test_results:
        status = result["status"]
        if status == "PASSED":
            status_class = "badge-pass"
        elif status == "FAILED":
            status_class = "badge-fail"
        elif status == "SKIPPED":
            status_class = "badge-skipped"
        elif status == "DESELECTED":
            status_class = "badge-deselected"
        else:
            status_class = "badge-not-run"

        error = html.escape(result["error"])
        error_detail = (
            f'<details class="error-detail"><summary>View failure details</summary>'
            f'<pre>{error}</pre></details>'
            if error else ""
        )
        duration = f'{result["duration"]:.2f}s'

        rows += f"""
        <tr>
            <td><div class="test-name">{html.escape(result["test_name"])}</div>{error_detail}</td>
            <td>
                <span class="badge {status_class}">
                    {status}
                </span>
            </td>
            <td>{duration}</td>
        </tr>
        """

    html_report = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">

        <title>Playwright Automation Test Report</title>

        <style>
            :root {{
                color-scheme: light;
                font-family: "Segoe UI", Arial, sans-serif;
                color: #172033;
                background: #f3f6fb;
            }}
            * {{ box-sizing: border-box; }}
            body {{ margin: 0; padding: 36px 20px; }}
            .container {{ max-width: 1180px; margin: 0 auto; }}
            .header {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                gap: 24px;
                padding: 30px 34px;
                color: white;
                background: linear-gradient(120deg, #14213d, #263f70);
                border-radius: 18px;
                box-shadow: 0 12px 30px rgba(20, 33, 61, .16);
            }}
            .eyebrow {{ margin: 0 0 8px; color: #b7c8e8; font-size: 12px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; }}
            .header h1 {{ margin: 0; font-size: clamp(24px, 4vw, 34px); }}
            .subtitle {{ margin: 8px 0 0; color: #d2dcef; }}
            .status {{
                flex: 0 0 auto;
                padding: 11px 16px;
                border: 1px solid rgba(255,255,255,.25);
                border-radius: 999px;
                background: rgba(255,255,255,.12);
                font-size: 14px;
                font-weight: 700;
            }}
            .metrics {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(155px, 1fr));
                gap: 14px;
                margin: 22px 0;
            }}
            .metric {{
                position: relative;
                overflow: hidden;
                padding: 19px 20px;
                background: white;
                border: 1px solid #e7ebf2;
                border-radius: 14px;
                box-shadow: 0 5px 16px rgba(24, 39, 75, .05);
            }}
            .metric::before {{ position: absolute; inset: 0 auto 0 0; width: 4px; background: #8292aa; content: ""; }}
            .metric-pass::before {{ background: #16a36a; }}
            .metric-fail::before {{ background: #dc4560; }}
            .metric-skipped::before {{ background: #e4a11b; }}
            .metric-label {{ color: #68758a; font-size: 13px; font-weight: 600; }}
            .metric-value {{ margin-top: 8px; font-size: 30px; font-weight: 750; }}
            .card {{
                padding: 25px;
                background: white;
                border: 1px solid #e7ebf2;
                border-radius: 16px;
                box-shadow: 0 5px 16px rgba(24, 39, 75, .05);
            }}
            .card-heading {{ display: flex; justify-content: space-between; align-items: end; gap: 16px; margin-bottom: 18px; }}
            .card h2 {{ margin: 0; font-size: 20px; }}
            .timestamp {{ margin: 6px 0 0; color: #68758a; font-size: 13px; }}
            .table-wrap {{ overflow-x: auto; }}
            table {{ width: 100%; border-collapse: collapse; }}
            th {{ position: sticky; top: 0; z-index: 1; padding: 13px 15px; color: #536177; background: #f5f7fb; font-size: 12px; letter-spacing: .04em; text-align: left; text-transform: uppercase; }}
            td {{ padding: 14px 15px; border-bottom: 1px solid #edf0f5; vertical-align: top; }}
            tbody tr:hover {{ background: #f8faff; }}
            th:nth-child(2), td:nth-child(2) {{ width: 120px; }}
            th:last-child, td:last-child {{ width: 100px; white-space: nowrap; }}
            .test-name {{ font-weight: 600; overflow-wrap: anywhere; }}
            .badge {{ display: inline-block; padding: 5px 10px; border-radius: 999px; font-size: 11px; font-weight: 750; letter-spacing: .03em; }}
            .badge-pass {{ color: #087443; background: #e1f6eb; }}
            .badge-fail {{ color: #ad263d; background: #fde8ec; }}
            .badge-skipped {{ color: #95600a; background: #fff3d6; }}
            .badge-deselected {{ color: #526074; background: #edf0f4; }}
            .badge-not-run {{ color: #2456a6; background: #e7efff; }}
            .error-detail {{ margin-top: 10px; color: #a52c40; font-size: 12px; }}
            .error-detail summary {{ cursor: pointer; font-weight: 650; }}
            .error-detail pre {{ max-height: 280px; overflow: auto; margin: 8px 0 0; padding: 12px; color: #632332; background: #fff5f6; border: 1px solid #f5d6dc; border-radius: 8px; font: 12px/1.5 Consolas, monospace; white-space: pre-wrap; overflow-wrap: anywhere; }}
            .empty {{ padding: 26px; color: #68758a; text-align: center; }}
            .footer {{ margin-top: 20px; color: #8994a6; font-size: 12px; text-align: center; }}
            @media (max-width: 650px) {{
                body {{ padding: 18px 12px; }}
                .header {{ align-items: flex-start; flex-direction: column; padding: 24px; }}
                .card {{ padding: 18px 14px; }}
                th, td {{ padding: 11px 10px; }}
            }}
        </style>
    </head>

    <body>

    <div class="container">

        <div class="header">
            <div>
                <p class="eyebrow">Automated test run</p>
                <h1>Playwright Test Report</h1>
                <p class="subtitle">Pytest execution summary and case details</p>
            </div>
            <div class="status">
                {"✓ All tests passed" if overall_status == "PASSED" else "✕ Review test results"}
            </div>
        </div>


        <div class="metrics">

            <div class="metric">
                <div class="metric-label">Total Tests</div>
                <div class="metric-value">{total}</div>
            </div>

            <div class="metric metric-pass">
                <div class="metric-label">Passed</div>
                <div class="metric-value">{passed}</div>
            </div>

            <div class="metric metric-fail">
                <div class="metric-label">Failed</div>
                <div class="metric-value">{failed}</div>
            </div>

            <div class="metric metric-skipped">
                <div class="metric-label">Skipped</div>
                <div class="metric-value">{skipped}</div>
            </div>

            <div class="metric">
                <div class="metric-label">Not Run</div>
                <div class="metric-value">{not_run}</div>
            </div>

            <div class="metric">
                <div class="metric-label">Deselected</div>
                <div class="metric-value">{deselected}</div>
            </div>

        </div>


        <div class="card">
            <div class="card-heading">
                <div>
                    <h2>Test case results</h2>
                    <p class="timestamp">Run finished: {report_time}</p>
                </div>
            </div>
            <div class="table-wrap">
            <table>

                <thead>
                    <tr>
                        <th>Test Case</th>
                        <th>Status</th>
                        <th>Duration</th>
                    </tr>
                </thead>

                <tbody>{rows or '<tr><td class="empty" colspan="3">No tests were collected.</td></tr>'}</tbody>

            </table>
            </div>
        </div>


        <div class="footer">
            Generated automatically by Playwright + Pytest
        </div>

    </div>

    </body>
    </html>
    """

    report_path = (
        report_folder
        / f"playwright_automation_report_{report_file_time}.html"
    )

    with open(report_path, "w", encoding="utf-8") as report_file:
        report_file.write(html_report)

    print("\n========================================")
    print("    PLAYWRIGHT AUTOMATION TEST REPORT")
    print("========================================")
    print(f"Total Tests : {total}")
    print(f"Passed      : {passed}")
    print(f"Failed      : {failed}")
    print(f"Skipped     : {skipped}")
    print(f"Not Run     : {not_run}")
    print(f"Deselected  : {deselected}")
    print(f"Overall     : {overall_status}")
    print(f"Report      : {report_path}")
    print("========================================")