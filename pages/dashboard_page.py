import re
from playwright.sync_api import Page, expect
from utils.helper import wait_for_page_load


class DashboardPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    # ── Locators ──────────────────────────────────────────────────────────────
    @property
    def general_dashboard_link(self):
       return self.page.get_by_role("link", name="Dashboard")

    @property
    def trainer_link(self):
        return self.page.locator(
            '#moduleList a[href="/generaltrainermaster/list"]'
        )

    @property
    def trainee_link(self):
        return self.page.get_by_role(
            "link",
            name=re.compile(r"Trainee Details", re.IGNORECASE),
        )

    def user_menu_button(self, display_name: str):
        return self.page.get_by_role("button", name=display_name)

    def logout_link(self):
        return self.page.get_by_role("link", name="Logout")

    # ── Actions ───────────────────────────────────────────────────────────────
    def navigate_to_trainer_section(self) -> None:
        self.trainer_link.click()
        wait_for_page_load(self.page)

    def navigate_to_trainee_details(self) -> None:
        self.trainee_link.click()
        trainees_link = self.page.locator("#moduleList").get_by_role(
            "link",
            name=re.compile(r"^\s*Trainees\s*$", re.IGNORECASE),
        )
        expect(trainees_link).to_be_visible(timeout=10000)
        trainees_link.click()
        wait_for_page_load(self.page)

    def logout(self, display_name: str) -> None:
        self.user_menu_button(display_name).click()
        self.logout_link().click()
        wait_for_page_load(self.page)

    # ── Assertions ────────────────────────────────────────────────────────────
    def expect_dashboard_visible(self) -> None:
        expect(self.general_dashboard_link).to_be_visible()

    def expect_user_menu_visible(self, display_name: str) -> None:
        expect(self.user_menu_button(display_name)).to_be_visible()