from __future__ import annotations

from collections.abc import Sequence
from datetime import date, timedelta
import re

from playwright.sync_api import Page, expect

from pages.base_page import BasePage


class BatchPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self._batch_list_url: str | None = None

    # ── Navigation ────────────────────────────────────────────────────────────
    def open_activity_plan(self) -> None:
        """Navigate to Activity Plan section."""
        activity_plan = self.page.get_by_role("link", name="Activity Plan").first
        if not activity_plan.is_visible():
            activity_plan = self.page.get_by_text("Activity Plan", exact=False).first

        expect(activity_plan).to_be_visible(timeout=10000)
        activity_plan.click()

    def open_batches(self) -> None:
        """Navigate to Batches list page."""
        batches_link = self.page.get_by_role("link", name="Batches").first
        if not batches_link.is_visible():
            batches_link = self.page.get_by_text("Batches", exact=True).first

        expect(batches_link).to_be_visible(timeout=10000)
        batches_link.click()
        self.wait_for_network_idle()
        expect(self.page.locator("#DataTables_SearchById")).to_be_visible(timeout=15000)

    # ── Add / Edit Batch Form Actions ─────────────────────────────────────────
    def click_add_batch(self) -> None:
        """Click Add Batch button and wait for the form."""
        add_button = self.page.get_by_role("button", name="Add Batch").first
        if not add_button.is_visible():
            add_button = self.page.get_by_text("Add Batch", exact=False).first

        expect(add_button).to_be_visible(timeout=10000)
        add_button.click()
        expect(
            self.page.get_by_role("textbox", name="Batch Name *")
        ).to_be_visible(timeout=15000)

    def enter_batch_name(self, batch_name: str) -> None:
        """Fill dynamic batch name."""
        name_input = self.page.get_by_role("textbox", name="Batch Name *")
        expect(name_input).to_be_visible(timeout=10000)
        name_input.fill(batch_name)

    def fill_location(self, location: str = "Main Location") -> None:
        """Fill Custom1 (Batch Location) mandatory field if visible."""
        location_input = self.page.locator("#Custom1")
        if location_input.is_visible():
            location_input.fill(location)

    def select_frequency(self, frequency: str = "Daily") -> None:
        """Select batch frequency."""
        freq_combobox = self.page.get_by_role("combobox", name=frequency)
        if freq_combobox.is_visible():
            freq_combobox.click()
            self.page.get_by_role("treeitem", name=frequency).click()

    def enter_dates(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> None:
        """Select valid Start Date and End Date using the datepicker."""
        start = start_date or (date.today() + timedelta(days=1))
        end = end_date or (start + timedelta(days=6))
        self.select_datepicker_date("Start Date *", start, verify_value=False)
        self.select_datepicker_date("End Date *", end, verify_value=False)

    def enter_start_time(self, start_time: str = "05:00") -> None:
        """Enter Batch Start Time."""
        time_input = self.page.get_by_role("textbox", name="Batch Start Time *")
        expect(time_input).to_be_visible(timeout=10000)
        time_input.fill(start_time)

    def select_duration(self, hours: str = "01", minutes: str = "00") -> None:
        """Select Duration hours and minutes."""
        self.page.locator("#DurationHours").select_option(hours)
        self.page.locator("#DurationMinutes").select_option(minutes)

    def enable_active(self) -> None:
        """Enable Active checkbox."""
        active_checkbox = self.page.get_by_role("checkbox", name="Active")
        if not active_checkbox.is_checked():
            active_checkbox.check()

    def select_activities(self, activity_names: Sequence[str]) -> None:
        """Select one or more activities by their visible names."""
        if not activity_names:
            raise ValueError("At least one activity must be selected.")

        activity_dropdown_btn = self.page.locator(
            'button[data-id="CustomDropdownSelectedValue1"]'
        )
        for activity_name in activity_names:
            expect(activity_dropdown_btn).to_be_visible(timeout=10000)
            if activity_dropdown_btn.get_attribute("aria-expanded") != "true":
                activity_dropdown_btn.click()

            option_item = self.page.locator(".dropdown-menu.show").get_by_role(
                "option",
                name=activity_name,
                exact=True,
            )
            expect(option_item).to_be_visible(timeout=10000)
            option_item.click()

        self._close_activity_dropdown()

    def _close_activity_dropdown(self) -> None:
        dropdown_button = self.page.locator(
            'button[data-id="CustomDropdownSelectedValue1"]'
        )
        if (
            dropdown_button.count() > 0
            and dropdown_button.get_attribute("aria-expanded") == "true"
        ):
            dropdown_button.click()
            expect(dropdown_button).to_have_attribute("aria-expanded", "false")

    def save_batch(self) -> None:
        """Click Save & Close (or Save) button."""
        self._close_activity_dropdown()
        save_button = self.page.get_by_role("button", name="Save & Close")
        if not save_button.is_visible():
            save_button = self.page.get_by_role("button", name=re.compile(r"^Save$", re.IGNORECASE))

        expect(save_button).to_be_visible(timeout=10000)
        save_button.click()
        self.wait_for_network_idle()

    def open_batch_for_edit(self, batch_name: str) -> None:
        """Open the edit form for a batch shown in the list."""
        batch_row = self.page.get_by_role("row").filter(has_text=batch_name)
        expect(batch_row).to_be_visible(timeout=15000)

        self._batch_list_url = self.page.url
        edit_link = batch_row.get_by_role("link").first
        expect(edit_link).to_be_visible(timeout=10000)
        edit_link.click()
        self.wait_for_network_idle()

    def save_batch_changes(self) -> None:
        """Save changes from the batch edit form."""
        self.page.get_by_role("button", name="Toggle Dropdown").click()
        save_button = self.page.get_by_role("button", name="Save", exact=True)
        expect(save_button).to_be_visible(timeout=10000)
        save_button.click()
        self.wait_for_network_idle()

    def return_to_batch_list(self) -> None:
        """Return from the edit form to the batches list."""
        search_box = self.page.locator("#DataTables_SearchById")
        if not search_box.is_visible():
            if self._batch_list_url is None:
                raise RuntimeError(
                    "The batch list URL is unknown; open a batch from the list first."
                )
            self.page.goto(self._batch_list_url, wait_until="networkidle")

        expect(search_box).to_be_visible(timeout=15000)

    # ── Search & Verification ─────────────────────────────────────────────────
    def search_batch(self, batch_name: str) -> None:
        """Search for batch by name in Batches table."""
        self.search_table(batch_name)

    def expect_batch_exists(self, batch_name: str) -> None:
        """Assert that the batch is visible in the table."""
        self.expect_text_in_table(batch_name, exact=True, timeout=15000)
