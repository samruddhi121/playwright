import sys
import os
from pathlib import Path
from datetime import datetime
sys.path.insert(0, os.path.dirname(__file__))
import pytest
from playwright.sync_api import Page
from pages.login_page import LoginPage
from pages.dashboard_page import DashboardPage
from pages.trainee_page import TraineePage
from pages.batch_page import BatchPage
from utils.test_data import USERS
# Store results of all tests
test_results = []


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when == "call":
        test_results.append({
            "test_name": item.name,
            "status": report.outcome.upper(),
        })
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
def logged_in_page(page: Page) -> Page:
    """Returns a page already logged in as admin."""
    lp = LoginPage(page)
    lp.goto()
    lp.login(USERS["admin"]["email"], USERS["admin"]["password"])
    return page


def test_browser_size(page):
    print("Viewport:", page.viewport_size)

    size = page.evaluate("""
    () => ({
        outerWidth: window.outerWidth,
        outerHeight: window.outerHeight,
        innerWidth: window.innerWidth,
        innerHeight: window.innerHeight
    })
    """)

    print("Browser Size:", size)
def pytest_sessionfinish(session, exitstatus):
    report_folder = Path("reports")
    report_folder.mkdir(exist_ok=True)

    report_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    report_file_time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    total = len(test_results)
    passed = sum(1 for result in test_results if result["status"] == "PASSED")
    failed = sum(1 for result in test_results if result["status"] == "FAILED")

    overall_status = "PASSED" if failed == 0 else "FAILED"

    rows = ""

    for result in test_results:
        status_class = (
            "badge-pass"
            if result["status"] == "PASSED"
            else "badge-fail"
        )

        rows += f"""
        <tr>
            <td>{result["test_name"]}</td>
            <td>
                <span class="badge {status_class}">
                    {result["status"]}
                </span>
            </td>
        </tr>
        """

    html_report = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">

        <title>Trainee Automation Test Report</title>

        <style>
            body {{
                font-family: Arial, sans-serif;
                background: #f4f6f9;
                margin: 0;
                padding: 40px;
                color: #1f2937;
            }}

            .container {{
                max-width: 1100px;
                margin: auto;
            }}

            .header {{
                background: linear-gradient(135deg, #1f2937, #374151);
                color: white;
                padding: 30px;
                border-radius: 16px;
                margin-bottom: 25px;
            }}

            .header h1 {{
                margin: 0 0 8px 0;
            }}

            .status {{
                margin-top: 20px;
                padding: 18px;
                background: rgba(255,255,255,0.12);
                border-radius: 12px;
                font-size: 24px;
                font-weight: bold;
            }}

            .metrics {{
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 18px;
                margin-bottom: 25px;
            }}

            .metric {{
                background: white;
                padding: 25px;
                border-radius: 14px;
                box-shadow: 0 3px 12px rgba(0,0,0,0.06);
            }}

            .metric-label {{
                color: #6b7280;
                font-size: 13px;
                margin-bottom: 8px;
            }}

            .metric-value {{
                font-size: 30px;
                font-weight: bold;
            }}

            .card {{
                background: white;
                padding: 25px;
                border-radius: 14px;
                box-shadow: 0 3px 12px rgba(0,0,0,0.06);
            }}

            table {{
                width: 100%;
                border-collapse: collapse;
            }}

            th {{
                text-align: left;
                background: #f8fafc;
                padding: 14px;
            }}

            td {{
                padding: 15px;
                border-bottom: 1px solid #e5e7eb;
            }}

            .badge {{
                padding: 6px 12px;
                border-radius: 20px;
                font-size: 12px;
                font-weight: bold;
            }}

            .badge-pass {{
                background: #dcfce7;
                color: #166534;
            }}

            .badge-fail {{
                background: #fee2e2;
                color: #991b1b;
            }}

            .footer {{
                text-align: center;
                color: #9ca3af;
                font-size: 12px;
                margin-top: 25px;
            }}
        </style>
    </head>

    <body>

    <div class="container">

        <div class="header">
            <h1>🧪 Trainee Automation Test Report</h1>
            <p>Automated Playwright + Pytest Execution Report</p>

            <div class="status">
                Overall Result:
                {"✓ PASSED" if overall_status == "PASSED" else "✗ FAILED"}
            </div>
        </div>


        <div class="metrics">

            <div class="metric">
                <div class="metric-label">Total Tests</div>
                <div class="metric-value">{total}</div>
            </div>

            <div class="metric">
                <div class="metric-label">Passed</div>
                <div class="metric-value">{passed}</div>
            </div>

            <div class="metric">
                <div class="metric-label">Failed</div>
                <div class="metric-value">{failed}</div>
            </div>

        </div>


        <div class="card">

            <h2>Test Execution Results</h2>

            <p>
                <b>Execution Date & Time:</b> {report_time}
            </p>

            <table>

                <thead>
                    <tr>
                        <th>Test Case</th>
                        <th>Status</th>
                    </tr>
                </thead>

                <tbody>
                    {rows}
                </tbody>

            </table>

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
        / f"trainee_automation_report_{report_file_time}.html"
    )

    with open(report_path, "w", encoding="utf-8") as report_file:
        report_file.write(html_report)

    print("\n========================================")
    print("    TRAINEE AUTOMATION TEST REPORT")
    print("========================================")
    print(f"Total Tests : {total}")
    print(f"Passed      : {passed}")
    print(f"Failed      : {failed}")
    print(f"Overall     : {overall_status}")
    print(f"Report      : {report_path}")
    print("========================================")