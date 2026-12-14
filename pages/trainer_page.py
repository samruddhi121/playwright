from __future__ import annotations

import re

from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from utils.helper import accept_terms_dialog


class TrainerPage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)

    @property
    def add_trainer_link(self):
        return self.page.get_by_role(
            "link",
            name=re.compile(r"Add Trainer", re.IGNORECASE),
        )

    @property
    def first_name_input(self):
        return self.page.get_by_role("textbox", name="First Name *")

    @property
    def last_name_input(self):
        return self.page.get_by_role("textbox", name="Last Name *")

    @property
    def email_input(self):
        return self.page.get_by_role("textbox", name="Email Address/Username *")

    @property
    def mobile_input(self):
        return self.page.get_by_role("textbox", name="Mobile Number *")

    def open_list(self) -> None:
        self.goto_path("generaltrainermaster/list")
        self.wait_for_network_idle()
        expect(self.add_trainer_link).to_be_visible(timeout=15000)

    def ensure_active_joining_code(self, *, create_if_missing: bool) -> None:
        self.goto_path("dbtmorganisationcentrewisejoiningcode/trainerlist")
        self.wait_for_network_idle()
        self.select_status_filter_and_show("Available")
        if self.has_table_rows():
            return
        if not create_if_missing:
            raise AssertionError(
                "No available trainer joining code exists. Create one before "
                "opening the trainer registration form."
            )

        self.page.get_by_role("link", name="Create Trainer Joining Code").click()
        expect(self.page).to_have_url(
            re.compile(
                r"/dbtmorganisationcentrewisejoiningcode/create(?:\?|$)",
                re.IGNORECASE,
            ),
            timeout=20000,
        )
        quantity_input = self.page.get_by_role(
            "textbox",
            name=re.compile(r"Joining Code Quantity", re.IGNORECASE),
        )
        expect(quantity_input).to_be_visible(timeout=10000)
        quantity_input.fill("1")
        self.click_save_and_close()
        self.wait_for_network_idle()
        expect(self.page).to_have_url(
            re.compile(
                r"/dbtmorganisationcentrewisejoiningcode/trainerlist(?:\?|$)",
                re.IGNORECASE,
            ),
            timeout=20000,
        )
        self.select_status_filter_and_show("Available")
        if not self.has_table_rows():
            raise AssertionError(
                "The trainer joining-code setup did not create an available code."
            )

    def open_add_form(self, *, create_joining_code: bool = False) -> None:
        self.ensure_active_joining_code(create_if_missing=create_joining_code)
        self.open_list()
        self.add_trainer_link.click(no_wait_after=True)
        expect(self.page).to_have_url(
            re.compile(
                r"/DBTMGeneralTrainerMaster/TrainerRegistration(?:\?|$)",
                re.IGNORECASE,
            ),
            timeout=20000,
        )
        expect(self.first_name_input).to_be_visible(timeout=15000)

    def expect_add_form_fields_visible(self) -> None:
        for field in (
            self.first_name_input,
            self.last_name_input,
            self.email_input,
            self.mobile_input,
            self.page.get_by_role("button", name="Save & Close"),
        ):
            expect(field).to_be_visible(timeout=10000)

    def _select_first_open_dropdown_option(self) -> None:
        search_input = self.page.locator('input[type="search"]:visible')
        expect(search_input).to_have_count(1, timeout=10000)
        search_input.press("ArrowDown")
        search_input.press("Enter")

    def add_trainer(
        self,
        *,
        first_name: str,
        last_name: str,
        email: str,
        mobile: str,
        specialization: str = "Weight Management",
        title: str = "Mr",
        gender: str = "Male",
    ) -> None:
        self.open_add_form(create_joining_code=True)

        self.select_select2_option(
            "#select2-TrainerSpecializationEnumId-container",
            specialization,
        )

        title_dropdown = self.page.get_by_role(
            "combobox",
            name="---------Select----------",
        ).first
        title_dropdown.click()
        self.page.get_by_role("treeitem", name=title, exact=True).click()

        self.first_name_input.fill(first_name)
        self.last_name_input.fill(last_name)
        self.last_name_input.press("Tab")
        self._select_first_open_dropdown_option()

        selected_gender = self.page.get_by_role("combobox", name=gender, exact=True)
        expect(selected_gender).to_be_visible(timeout=10000)
        selected_gender.press("Tab")

        self.email_input.fill(email)
        self.email_input.press("Tab")
        self._select_first_open_dropdown_option()
        self.mobile_input.fill(mobile)

        accept_terms_dialog(self.page)
        self.click_save_and_close()
        self.wait_for_network_idle()

    def expect_trainer_exists(self, search_term: str) -> None:
        expect(self.page).to_have_url(
            re.compile(r"generaltrainermaster/list", re.IGNORECASE),
            timeout=20000,
        )
        self.search_table(search_term)
        self.expect_text_in_table(search_term, exact=False, timeout=15000)
