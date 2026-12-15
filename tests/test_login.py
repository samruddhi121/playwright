import re

import pytest
from playwright.sync_api import Page, expect

from pages.login_page import LoginPage


@pytest.mark.login
@pytest.mark.public_smoke
def test_login_form_visible_on_load(login_page: LoginPage) -> None:
    """Verify the login form fields and submit button are visible."""
    login_page.goto()
    login_page.expect_login_page_visible()


@pytest.mark.login
@pytest.mark.public_smoke
def test_password_visibility_toggle(login_page: LoginPage) -> None:
    """Verify the password visibility toggle switches the input type."""
    login_page.goto()
    login_page.fill_email("qa-smoke@example.invalid")
    login_page.fill_password("not-a-real-password")

    expect(login_page.password_input).to_have_attribute("type", "password")
    login_page.toggle_password_visibility()
    expect(login_page.password_input).to_have_attribute("type", "text")


@pytest.mark.login
@pytest.mark.public_smoke
def test_remember_me_checkbox_can_be_toggled(login_page: LoginPage) -> None:
    """Verify the Remember Me checkbox can be checked and unchecked."""
    login_page.goto()
    login_page.check_remember_me()
    expect(login_page.remember_me).to_be_checked()
    login_page.remember_me.uncheck()
    expect(login_page.remember_me).not_to_be_checked()


@pytest.mark.login
@pytest.mark.public_smoke
def test_login_rejects_missing_password(
    page: Page,
    login_page: LoginPage,
) -> None:
    """Submitting only an email keeps the user on the login form."""
    login_page.goto()
    login_page.fill_email("qa-smoke@example.invalid")
    login_page.login_button.click()
    login_page.expect_login_page_visible()
    expect(page).not_to_have_url(re.compile(r"dbtmdashboard", re.IGNORECASE))
