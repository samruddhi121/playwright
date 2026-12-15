from __future__ import annotations

import re

from playwright.sync_api import Page, expect

from pages.base_page import BasePage


class DashboardPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)

    # ── Locators ──────────────────────────────────────────────────────────────
    @property
    def general_dashboard_link(self):
        return self.page.get_by_role("link", name="Dashboard")

    @property
    def trainer_link(self):
        return self.page.locator('a[href="/generaltrainermaster/list"]:visible')

    def user_menu_button(self, display_name: str):
        return self.page.get_by_role("button", name=display_name)

    def logout_link(self):
        return self.page.get_by_role("link", name="Logout")

    # ── Actions ───────────────────────────────────────────────────────────────
    def navigate_to_trainer_section(self) -> None:
        expect(self.trainer_link).to_be_visible(timeout=10000)
        self.trainer_link.click(no_wait_after=True)
        expect(self.page).to_have_url(
            re.compile(r"/generaltrainermaster/list", re.IGNORECASE),
            timeout=20000,
        )
        expect(self.page.locator("table")).to_be_visible(timeout=15000)

    def navigate_to_trainee_details(self) -> None:
        self.goto_path("dbtmtraineedetails/list")
        expect(self.page).to_have_url(
            re.compile(r"/dbtmtraineedetails/list(?:\?|$)", re.IGNORECASE),
            timeout=20000,
        )
        expect(self.page.locator("#ShowDataId")).to_be_visible(timeout=15000)

    def logout(self, display_name: str) -> None:
        self.user_menu_button(display_name).click()
        self.logout_link().click(no_wait_after=True)
        expect(
            self.page.get_by_role(
                "textbox",
                name="Email Address/Username *",
            )
        ).to_be_visible(timeout=20000)

    # ── Assertions ────────────────────────────────────────────────────────────
    def expect_dashboard_visible(self) -> None:
        expect(self.general_dashboard_link).to_be_visible()

    def expect_user_menu_visible(self, display_name: str) -> None:
        expect(self.user_menu_button(display_name)).to_be_visible()
