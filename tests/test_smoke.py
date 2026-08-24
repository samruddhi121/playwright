import pytest
from playwright.sync_api import Page, expect
from pages.login_page import LoginPage
from pages.dashboard_page import DashboardPage
from pages.trainee_page import TraineePage
from utils.test_data import USERS, TRAINERS
from utils.helper import select_dropdown_option
import re
from playwright.sync_api import Page, expect


USER = USERS["admin"]


# ── 1. Login ──────────────────────────────────────────────────────────────────

@pytest.mark.smoke
@pytest.mark.login
def test_login_with_valid_credentials(page: Page) -> None:
    """User can log in with valid credentials."""
    page.goto("http://dbtm-stage-admin.coditech.co.in/")
    page.get_by_role("textbox", name="Email Address/Username *").click()
    page.get_by_role("textbox", name="Email Address/Username *").fill("gajendrapardhi18@yopmail.com")
    page.get_by_role("textbox", name="Email Address/Username *").press("Tab")
    page.get_by_role("textbox", name="Password *").fill("User@123")
    page.locator("#RememberMe").check()
    page.get_by_role("button", name="Log In ").click()
    expect(page).to_have_url(re.compile("dbtmdashboard"))


# ── 2. Dashboard ──────────────────────────────────────────────────────────────



@pytest.mark.smoke
@pytest.mark.dashboard
def test_dashboard_loads(page: Page) -> None:
    """Dashboard stat cards are visible after login."""
    page.goto("http://dbtm-stage-admin.coditech.co.in/")
    page.get_by_role("textbox", name="Email Address/Username *").click()
    page.get_by_role("textbox", name="Email Address/Username *").fill("gajendrapardhi18@yopmail.com")
    page.get_by_role("textbox", name="Email Address/Username *").press("Tab")
    page.get_by_role("textbox", name="Password *").fill("User@123")
    page.get_by_role("button", name="Log In ").click()
    page.wait_for_load_state("networkidle")
    expect(page).to_have_url(re.compile("dbtmdashboard"))



# ── 3. Trainer role dropdown ──────────────────────────────────────────────────
@pytest.mark.smoke
@pytest.mark.dashboard
def test_trainer_role_dropdown(page: Page) -> None:
    """Trainer list shows entries for Centre Owner and Trainer roles."""
    page.goto("http://dbtm-stage-admin.coditech.co.in/")
    page.get_by_role("textbox", name="Email Address/Username *").click()
    page.get_by_role("textbox", name="Email Address/Username *").fill("gajendrapardhi18@yopmail.com")
    page.get_by_role("textbox", name="Email Address/Username *").press("Tab")
    page.get_by_role("textbox", name="Password *").fill("User@123")
    page.locator("#RememberMe").check()
    page.get_by_role("button", name="Log In ").click()

    # Navigate to Trainers section
    page.get_by_role("link", name=" Trainers").click()
    expect(page.get_by_role("button", name="Show")).to_be_visible()

    # Filter by Centre Owner and verify list has entries
    page.get_by_role("combobox", name="All").click()
    page.get_by_role("treeitem", name="Centre Owner").click()
    page.get_by_role("button", name="Show").click()
    page.wait_for_load_state("networkidle")
    expect(page.locator("table tbody tr").first).to_be_visible()

    # Filter by Trainer and verify list has entries
    page.get_by_role("combobox", name="Centre Owner").click()
    page.get_by_role("treeitem", name="Trainer").click()
    page.get_by_role("button", name="Show").click()
    page.wait_for_load_state("networkidle")
    expect(page.locator("table tbody tr").first).to_be_visible()


# ── 4. Trainee Details page ───────────────────────────────────────────────────

@pytest.mark.smoke
@pytest.mark.trainee
def test_trainee_details_page_loads(page: Page) -> None:
    """Trainee Details page loads and Show button is visible."""
    login_page     = LoginPage(page)
    dashboard_page = DashboardPage(page)
    trainee_page   = TraineePage(page)

    login_page.goto()
    login_page.login(USER["email"], USER["password"])
    dashboard_page.navigate_to_trainee_details()

    trainee_page.expect_trainee_page_visible()


# ── 5. Filter trainees by trainer ─────────────────────────────────────────────

@pytest.mark.smoke
@pytest.mark.trainee
def test_filter_trainees_by_trainer(page: Page) -> None:
    """Trainee list can be filtered by trainer name."""
    login_page     = LoginPage(page)
    dashboard_page = DashboardPage(page)
    trainee_page   = TraineePage(page)

    login_page.goto()
    login_page.login(USER["email"], USER["password"])
    dashboard_page.navigate_to_trainee_details()

    select_dropdown_option(page, "All", "All")
    trainee_page.filter_by_trainer(TRAINERS["rohit_sharma"])


# ── 6. Add Trainee page opens ─────────────────────────────────────────────────

@pytest.mark.smoke
@pytest.mark.trainee
def test_add_trainee_page_opens(page: Page) -> None:
    """Add Trainee page loads with Toggle Dropdown visible."""
    login_page     = LoginPage(page)
    dashboard_page = DashboardPage(page)
    trainee_page   = TraineePage(page)

    login_page.goto()
    login_page.login(USER["email"], USER["password"])
    dashboard_page.navigate_to_trainee_details()
    trainee_page.filter_by_trainer(TRAINERS["rohit_sharma"])
    trainee_page.click_add_trainee()
    trainee_page.open_toggle_dropdown()

    trainee_page.expect_toggle_dropdown_visible()


# ── 7. Logout ─────────────────────────────────────────────────────────────────

@pytest.mark.smoke
@pytest.mark.login
def test_logout(page: Page) -> None:
    """User can log out and is returned to the login page."""
    login_page     = LoginPage(page)
    dashboard_page = DashboardPage(page)

    login_page.goto()
    login_page.login(USER["email"], USER["password"])
    dashboard_page.expect_dashboard_visible()

    dashboard_page.logout(USER["display_name"])

    login_page.expect_login_page_visible()