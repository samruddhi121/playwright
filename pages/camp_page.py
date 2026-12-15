from __future__ import annotations

from datetime import date, timedelta
import re

from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from utils.test_data import BATCH_ACTIVITIES


class CampPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def create_camp(
        self,
        camp_name: str,
        *,
        location: str = "QA Test Ground",
        start_date: date | None = None,
        end_date: date | None = None,
        start_time: str = "05:00",
        duration_hours: str = "01",
        duration_minutes: str = "00",
        activity_name: str = BATCH_ACTIVITIES[0],
    ) -> None:
        """Create an active camp under Activity Plan -> Camp."""
        self.page.get_by_role(
            "link",
            name=re.compile(r"Activity Plan", re.IGNORECASE),
        ).click()
        self.page.get_by_role(
            "link",
            name=re.compile(r"Camp", re.IGNORECASE),
        ).click()
        self.page.get_by_role(
            "button",
            name=re.compile(r"Add Camp", re.IGNORECASE),
        ).click()
        expect(self.page).to_have_url(
            re.compile(r"/dbtmcampmaster/create(?:\?|$)", re.IGNORECASE),
            timeout=20000,
        )
        self.wait_for_network_idle()

        self.page.get_by_role("textbox", name="Camp Name *").fill(camp_name)
        self.page.get_by_role("textbox", name="Camp Location").fill(location)
        search_inputs = self.page.locator('input[type="search"]:visible')
        if search_inputs.count() > 2:
            search_inputs.nth(2).press("Tab")

        start = start_date or (date.today() + timedelta(days=1))
        end = end_date or (start + timedelta(days=6))
        self.select_datepicker_date("Camp Start Date *", start)
        self.select_datepicker_date("Camp End Date *", end)

        self.page.get_by_role("textbox", name="Camp Time *").fill(start_time)
        self.page.locator("#DurationHours").select_option(duration_hours)
        self.page.locator("#DurationMinutes").select_option(duration_minutes)

        active = self.page.get_by_role("checkbox", name="Active")
        if not active.is_checked():
            active.check()

        activity_select = self.page.locator("#ActivityDropdownDiv select").first
        if activity_select.count():
            activity_select.select_option(label=activity_name)
        else:
            activity_dropdown = self.page.locator("#ActivityDropdownDiv").get_by_role(
                "combobox"
            ).first
            activity_dropdown.click()
            self.page.get_by_role("option", name=activity_name, exact=True).click()

        self.click_save_and_close()
        expect(self.page.get_by_text(camp_name, exact=True)).to_be_visible(
            timeout=20000
        )

    def expect_camp_exists(self, camp_name: str) -> None:
        """Open the camp list, search by name, and verify the camp appears."""
        self.goto_path("dbtmcampmaster/list")
        self.search_table(camp_name)
        self.expect_text_in_table(camp_name, exact=True, timeout=15000)
