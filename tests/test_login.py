import pytest
from playwright.sync_api import Page, expect
from pytest_playwright.pytest_playwright import page
from pages.login_page import LoginPage
from pages.dashboard_page import DashboardPage
from utils.test_data import USERS

USER = USERS["admin"]


@pytest.mark.login
def test_login_form_visible_on_load(page: Page) -> None:
    login_page = LoginPage(page)
    login_page.goto()
    login_page.expect_login_page_visible()

def test_login_success(page, login_page, dashboard_page):
    login_page.goto()

    login_page.login(
        USERS["admin"]["email"],
        USERS["admin"]["password"]
    )

    print("\n========== AFTER LOGIN ==========")
    print("URL:", page.url)
    print("TITLE:", page.title())
    print("=================================\n")

    page.wait_for_timeout(3000)

    dashboard_page.expect_dashboard_visible()
   

@pytest.mark.login
def test_password_visibility_toggle(page: Page) -> None:
    login_page = LoginPage(page)
    login_page.goto()
    login_page.fill_email(USER["email"])
    login_page.fill_password(USER["password"])
    login_page.toggle_password_visibility()
    expect(login_page.password_input).to_be_visible()


@pytest.mark.login
def test_logout_returns_to_login(page: Page) -> None:
    login_page     = LoginPage(page)
    dashboard_page = DashboardPage(page)

    login_page.goto()
    login_page.login(USER["email"], USER["password"])
    dashboard_page.logout(USER["display_name"])
    login_page.expect_login_page_visible()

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