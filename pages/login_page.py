import re

from playwright.sync_api import Page, expect

from utils.test_data import BASE_URL


class LoginPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    # ── Locators ──────────────────────────────────────────────────────────────
    @property
    def email_input(self):
        return self.page.get_by_role("textbox", name="Email Address/Username *")

    @property
    def password_input(self):
        return self.page.get_by_role("textbox", name="Password *")

    @property
    def remember_me(self):
        return self.page.locator("#RememberMe")

    @property
    def show_password_icon(self):
        return self.page.locator("i.view-password")

    @property
    def login_button(self):
        return self.page.get_by_role("button", name="Log In ")

    # ── Actions ───────────────────────────────────────────────────────────────
    def goto(self) -> None:
        self.page.goto(BASE_URL, wait_until="domcontentloaded")
        self.expect_login_page_visible()

    def fill_email(self, email: str) -> None:
        self.email_input.click()
        self.email_input.fill(email)
        self.email_input.press("Tab")

    def fill_password(self, password: str) -> None:
        self.password_input.fill(password)

    def check_remember_me(self) -> None:
        self.remember_me.check()

    def toggle_password_visibility(self) -> None:
        expect(self.show_password_icon).to_be_visible(timeout=10000)
        self.show_password_icon.evaluate("(element) => element.click()")

    def click_login(self) -> None:
        expect(self.login_button).to_be_enabled(timeout=15000)
        self.login_button.click(no_wait_after=True)
        expect(
            self.page.get_by_role("link", name="Dashboard")
        ).to_be_visible(timeout=30000)

    def login(self, email: str, password: str, remember_me: bool = True) -> None:
        """Full login flow."""
        self.fill_email(email)
        self.fill_password(password)
        if remember_me:
            self.check_remember_me()
        self.click_login()

    # ── Assertions ────────────────────────────────────────────────────────────
    def expect_login_page_visible(self) -> None:
        expect(self.email_input).to_be_visible()
        expect(self.login_button).to_be_visible()

    def expect_login_button_visible(self) -> None:
        expect(self.login_button).to_be_visible()