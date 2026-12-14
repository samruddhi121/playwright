import re

import pytest
from playwright.sync_api import Page, expect

from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from pages.trainee_page import TraineePage
from utils.helper import accept_terms_dialog
from utils.test_data import BASE_URL, USERS


USER = USERS["admin"]


@pytest.mark.smoke
@pytest.mark.login
@pytest.mark.admin_required
def test_login_with_valid_credentials(
    page: Page,
    admin_credentials: tuple[str, str],
) -> None:
    """User can log in with valid credentials."""
    login_page = LoginPage(page)
    login_page.goto()
    login_page.login(*admin_credentials)

    expect(page).to_have_url(re.compile("dbtmdashboard"))
    dashboard_page = DashboardPage(page)
    dashboard_page.expect_dashboard_visible()
    dashboard_page.expect_user_menu_visible(USER["display_name"])


@pytest.mark.smoke
@pytest.mark.dashboard
@pytest.mark.admin_required
def test_dashboard_loads(
    logged_in_page: Page,
    dashboard_page: DashboardPage,
) -> None:
    """The dashboard is available after a successful login."""
    dashboard_page.expect_dashboard_visible()
    dashboard_page.expect_user_menu_visible(USER["display_name"])
    expect(logged_in_page).to_have_url(re.compile("dbtmdashboard"))


@pytest.mark.smoke
@pytest.mark.dashboard
@pytest.mark.admin_required
def test_trainer_role_dropdown(
    logged_in_page: Page,
    dashboard_page: DashboardPage,
) -> None:
    """Trainer list shows entries for Centre Owner and Trainer roles."""
    dashboard_page.navigate_to_trainer_section()
    role_filter = logged_in_page.locator("#SelectedDepartmentId")
    show_button = logged_in_page.locator("#ShowDataId")
    expect(role_filter).to_be_visible()

    for role in ("Centre Owner", "Trainer"):
        role_filter.select_option(label=role)
        show_button.click()
        expect(role_filter.locator("option:checked")).to_have_text(role)
        dashboard_page.expect_table_has_rows()


@pytest.mark.smoke
@pytest.mark.trainee
@pytest.mark.admin_required
def test_trainee_details_page_loads(
    logged_in_page: Page,
    dashboard_page: DashboardPage,
    trainee_page: TraineePage,
) -> None:
    """The trainee list page and its filter controls are available."""
    dashboard_page.navigate_to_trainee_details()
    trainee_page.expect_trainee_page_visible()


@pytest.mark.smoke
@pytest.mark.trainee
@pytest.mark.admin_required
def test_filter_trainees_by_trainer(
    logged_in_page: Page,
    dashboard_page: DashboardPage,
    trainee_page: TraineePage,
) -> None:
    """Trainee list can be filtered by one of its available trainers."""
    dashboard_page.navigate_to_trainee_details()
    trainer_options = logged_in_page.locator("#SelectedParameter1 option")
    expect(trainer_options.nth(1)).to_be_attached(timeout=10000)
    trainer_name = trainer_options.nth(1).inner_text().strip()
    assert trainer_name, "The trainer filter has no selectable trainer."
    trainee_page.filter_by_trainer(trainer_name)


@pytest.mark.smoke
@pytest.mark.trainee
@pytest.mark.admin_required
def test_add_trainee_page_opens(
    logged_in_page: Page,
    dashboard_page: DashboardPage,
) -> None:
    """The Add Trainee link opens the registration form."""
    dashboard_page.navigate_to_trainee_details()
    logged_in_page.locator(
        'a[href="/DBTMTraineeDetails/TraineeRegistration"]'
    ).click()
    expect(logged_in_page).to_have_url(
        re.compile(r"/DBTMTraineeDetails/TraineeRegistration$", re.IGNORECASE),
        timeout=20000,
    )
    expect(
        logged_in_page.get_by_role(
            "textbox",
            name=re.compile(r"First Name", re.IGNORECASE),
        )
    ).to_be_visible(timeout=15000)
    for field in (
        logged_in_page.get_by_role("textbox", name="Last Name *"),
        logged_in_page.get_by_role("textbox", name="Email Address *"),
        logged_in_page.get_by_role("textbox", name="Mobile Number *"),
        logged_in_page.get_by_role("button", name="Save & Close"),
    ):
        expect(field).to_be_visible(timeout=10000)


@pytest.mark.smoke
@pytest.mark.trainee
@pytest.mark.admin_required
def test_registration_terms_dialog_can_be_accepted(
    logged_in_page: Page,
) -> None:
    """Terms can be accepted without submitting or creating a record."""
    logged_in_page.goto(f"{BASE_URL}DBTMTraineeDetails/TraineeRegistration")
    terms_checkbox = logged_in_page.locator("#IsTermsAndCondition")
    expect(terms_checkbox).to_be_visible(timeout=15000)
    expect(terms_checkbox).not_to_be_checked()

    accept_terms_dialog(logged_in_page)
    expect(terms_checkbox).to_be_checked()


@pytest.mark.public_smoke
@pytest.mark.login
def test_login_rejects_empty_credentials(login_page: LoginPage) -> None:
    """Submitting an empty login form keeps the user on the login screen."""
    login_page.goto()
    login_page.login_button.click()
    login_page.expect_login_page_visible()


@pytest.mark.smoke
@pytest.mark.login
@pytest.mark.admin_required
def test_logout(
    login_page: LoginPage,
    dashboard_page: DashboardPage,
    admin_credentials: tuple[str, str],
) -> None:
    """User can log out and is returned to the login page."""
    login_page.goto()
    login_page.login(*admin_credentials)
    dashboard_page.expect_dashboard_visible()

    dashboard_page.logout(USER["display_name"])

    login_page.expect_login_page_visible()
