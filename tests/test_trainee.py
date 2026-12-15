from pathlib import Path
from uuid import uuid4

import pytest
from playwright.sync_api import Page

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from pages.trainee_page import TraineePage
from utils.helper import generate_unique_person
from utils.test_data import USERS
from utils.trainee_excel import build_bulk_trainees, prepare_trainee_excel


@pytest.mark.trainee
@pytest.mark.qa_mutation
@pytest.mark.admin_required
def test_add_trainee_type_1(
    logged_in_page: Page,
    trainee_page: TraineePage,
) -> None:
    """Register a trainee via an available joining code."""
    person = generate_unique_person("Joining", email_domain="yopmail.com")

    trainee_page.click_add_trainee()
    trainee_page.complete_type_1_trainee(
        title="Miss",
        first_name=person["first_name"],
        last_name=person["last_name"],
        display_name=person["display_name"],
        gender="Female",
        weight="67",
        height="145",
        specialization="Cricket-Right Hand Batsman & Wicketkeeper",
        email=person["email"],
        mobile=person["mobile"],
    )

    trainee_page.expect_trainee_saved(person["first_name"])


@pytest.mark.trainee
@pytest.mark.qa_mutation
@pytest.mark.admin_required
def test_add_trainee_from_trainee_list(
    logged_in_page: Page,
    trainee_page: TraineePage,
) -> None:
    """Register a trainee directly from the Trainee List Add button."""
    person = generate_unique_person("List", email_domain="yopmail.com")

    trainee_page.click_add_trainee_from_trainee_list()
    trainee_page.complete_type_1_trainee(
        title="Miss",
        first_name=person["first_name"],
        last_name=person["last_name"],
        display_name=person["display_name"],
        gender="Female",
        weight="80",
        height="180",
        specialization="Cricket-Right Hand Leg Spinner",
        email=person["email"],
        mobile=person["mobile"],
    )

    trainee_page.expect_trainee_saved(person["first_name"])


@pytest.mark.trainee
@pytest.mark.qa_mutation
@pytest.mark.admin_required
def test_add_trainee_type_3_bulk_upload(
    logged_in_page: Page,
    dashboard_page: DashboardPage,
    trainee_page: TraineePage,
    pytestconfig,
    tmp_path: Path,
) -> None:
    """Download bulk template, populate trainees, upload, and verify each appears."""
    number_of_trainees = int(pytestconfig.getoption("--trainee-count"))
    search_keyword = f"BulkQA{uuid4().hex[:6].upper()}"
    trainees = build_bulk_trainees(
        number_of_trainees,
        search_prefix=search_keyword,
    )

    dashboard_page.navigate_to_trainee_details()
    trainee_page.open_upload_trainee()
    template_path = trainee_page.download_upload_template(
        number_of_trainees,
        save_to=tmp_path / "trainee_template.xlsx",
    )
    upload_path = prepare_trainee_excel(
        template_path,
        str(tmp_path / "trainee_upload.xlsx"),
        trainees=trainees,
    )
    trainee_page.upload_trainee_excel(upload_path)

    trainee_page.expect_trainee_saved(search_keyword)
    for trainee in trainees:
        trainee_page.expect_trainee_exists(trainee["first_name"])


@pytest.mark.trainee
@pytest.mark.qa_mutation
@pytest.mark.admin_required
def test_add_trainee_type_4_free_registration(
    logged_in_page: Page,
    dashboard_page: DashboardPage,
    login_page: LoginPage,
    trainee_page: TraineePage,
) -> None:
    """Capture an available joining code, register publicly, and verify login."""
    person = generate_unique_person("FreeReg", email_domain="yopmail.com")
    password = f"Qa!{uuid4().hex[:10]}"

    trainee_page.open_joining_code_list()
    joining_code = trainee_page.get_first_joining_code()
    dashboard_page.logout(USERS["admin"]["display_name"])

    trainee_page.open_free_registration()
    trainee_page.enter_joining_code(joining_code)
    trainee_page.complete_free_registration(
        title="Miss",
        first_name=person["first_name"],
        last_name=person["last_name"],
        display_name=person["display_name"],
        gender="Female",
        email=person["email"],
        mobile=person["mobile"],
        password=password,
    )

    login_page.expect_login_page_visible()
    login_page.login(person["email"], password, remember_me=False)
    dashboard_page.expect_dashboard_visible()
