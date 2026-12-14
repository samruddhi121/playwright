from __future__ import annotations

from datetime import date
import re

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect

from utils.test_data import BASE_URL


class BasePage:
    """Shared base class for Playwright page objects."""

    _EMPTY_TABLE_PATTERN = re.compile(
        r"no (data available|matching records|records found)",
        re.IGNORECASE,
    )

    def __init__(self, page: Page) -> None:
        self.page = page

    def goto_path(self, path: str = "", *, wait_until: str = "domcontentloaded") -> None:
        """Navigate to a path relative to BASE_URL."""
        target = f"{BASE_URL}{path.lstrip('/')}"
        self.page.goto(target, wait_until=wait_until)

    def wait_for_network_idle(self) -> None:
        """Wait until network requests settle."""
        self.page.wait_for_load_state("networkidle")

    def search_table(self, query: str) -> None:
        """Search a DataTables grid using the standard search box and button."""
        search_box = self.page.locator("#DataTables_SearchById")
        expect(search_box).to_be_visible(timeout=15000)
        expect(search_box).to_be_enabled(timeout=15000)
        search_box.fill(query)
        self.page.locator("#DataTables_SearchButton").click()
        self.wait_for_network_idle()

    def select_status_filter_and_show(self, status_label: str = "Available") -> None:
        """Select a status option in #SelectedParameter2 and trigger #ShowDataId."""
        status_select = self.page.locator("#SelectedParameter2")
        expect(status_select).to_be_visible(timeout=15000)
        status_select.select_option(label=status_label)
        self.page.locator("#ShowDataId").click()
        self.wait_for_network_idle()

    def has_table_rows(self) -> bool:
        """Return True if the current table contains at least one non-empty data row."""
        rows = self.page.locator("table tbody tr")
        for index in range(rows.count()):
            row_text = rows.nth(index).inner_text().strip()
            if row_text and not self._EMPTY_TABLE_PATTERN.search(row_text):
                return True
        return False

    def expect_table_has_rows(self, timeout: int = 15000) -> None:
        """Assert that the first table row is visible and contains real data."""
        row = self.page.locator("table tbody tr").first
        expect(row).to_be_visible(timeout=timeout)
        row_text = row.inner_text().strip()
        assert row_text and not self._EMPTY_TABLE_PATTERN.search(row_text), (
            f"Expected table data, found: {row_text!r}"
        )

    def expect_text_in_table(
        self,
        text: str,
        *,
        exact: bool = False,
        timeout: int = 15000,
    ) -> None:
        """Assert that matching text is visible in the page/table."""
        expect(self.page.get_by_text(text, exact=exact).first).to_be_visible(
            timeout=timeout
        )

    def select_select2_option(
        self,
        container_selector: str,
        option_text: str,
        *,
        exact: bool = True,
    ) -> None:
        """Open a Select2 container and choose the matching treeitem option."""
        container = self.page.locator(container_selector)
        expect(container).to_be_visible(timeout=10000)
        container.click()
        option = self.page.get_by_role("treeitem", name=option_text, exact=exact)
        expect(option).to_be_visible(timeout=10000)
        option.click()

    def click_save_and_close(self) -> None:
        """Click the standard Save & Close button."""
        save_button = self.page.get_by_role("button", name="Save & Close")
        expect(save_button).to_be_visible(timeout=10000)
        expect(save_button).to_be_enabled(timeout=10000)
        save_button.click()

    def select_datepicker_date(
        self,
        field_name: str,
        target: date,
        *,
        expected_format: str = "%Y-%m-%d",
        verify_value: bool = True,
    ) -> None:
        """Select a date in a jQuery UI datepicker textbox."""
        field = self.page.get_by_role("textbox", name=field_name)
        expect(field).to_be_visible(timeout=10000)
        field.scroll_into_view_if_needed()
        field.click()

        calendar = self.page.locator("#ui-datepicker-div")
        try:
            calendar.wait_for(state="visible", timeout=3000)
        except PlaywrightTimeoutError:
            field.evaluate(
                """(element, value) => {
                    if (!window.jQuery || !window.jQuery.fn.datepicker) {
                        throw new Error("The date picker is not initialized.");
                    }
                    window.jQuery(element).datepicker("setDate", value);
                    window.jQuery(element).trigger("change");
                }""",
                target.strftime(expected_format),
            )
            if verify_value:
                expect(field).to_have_value(target.strftime(expected_format))
            return

        month_select = calendar.locator("select.ui-datepicker-month")
        year_select = calendar.locator("select.ui-datepicker-year")
        if month_select.count() > 0:
            month_select.select_option(str(target.month - 1))
        if year_select.count() > 0:
            year_select.select_option(str(target.year))

        day_link = calendar.locator(
            f"td[data-handler='selectDay'][data-month='{target.month - 1}']"
            f"[data-year='{target.year}'] a[data-date='{target.day}']"
        )
        if day_link.count() == 0:
            day_link = calendar.get_by_role(
                "link",
                name=str(target.day),
                exact=True,
            ).first
        day_link.click()
        if verify_value:
            expect(field).to_have_value(target.strftime(expected_format))
        expect(calendar).to_be_hidden(timeout=5000)
