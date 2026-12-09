import re

from playwright.sync_api import Page, expect

from utils.helper import accept_terms_dialog, wait_for_page_load
from utils.test_data import BASE_URL


class TrainerPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def add_trainer_link(self):
        return self.page.get_by_role("link", name=re.compile(r"Add Trainer", re.IGNORECASE))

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
        self.page.goto(f"{BASE_URL}generaltrainermaster/list")
        wait_for_page_load(self.page)
        expect(self.add_trainer_link).to_be_visible(timeout=15000)

    def ensure_active_joining_code(self) -> None:
        self.page.goto(
            f"{BASE_URL}dbtmorganisationcentrewisejoiningcode/trainerlist"
        )
        wait_for_page_load(self.page)
        self._show_available_joining_codes()
        if self._has_available_joining_code():
            return

        self.page.get_by_role(
            "link",
            name="Create Trainer Joining Code",
        ).click()
        expect(self.page).to_have_url(
            re.compile(
                r"/dbtmorganisationcentrewisejoiningcode/create(?:\?|$)",
                re.IGNORECASE,
            ),
            timeout=20000,
        )
        self.page.get_by_role(
            "textbox",
            name=re.compile(r"Joining Code Quantity", re.IGNORECASE),
        ).fill("1")
        self.page.get_by_role("button", name="Save & Close").click()
        expect(self.page).to_have_url(
            re.compile(
                r"/dbtmorganisationcentrewisejoiningcode/trainerlist(?:\?|$)",
                re.IGNORECASE,
            ),
            timeout=20000,
        )
        self._show_available_joining_codes()
        if not self._has_available_joining_code():
            raise AssertionError(
                "The trainer joining-code setup did not create an available code."
            )

    def _show_available_joining_codes(self) -> None:
        self.page.locator("#SelectedParameter2").select_option(label="Available")
        self.page.locator("#ShowDataId").click()
        wait_for_page_load(self.page)

    def _has_available_joining_code(self) -> bool:
        rows = self.page.locator("table tbody tr")
        for index in range(rows.count()):
            row_text = rows.nth(index).inner_text().strip().lower()
            if row_text and "no data available" not in row_text:
                return True
        return False

    def open_add_form(self) -> None:
        self.ensure_active_joining_code()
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
        self.open_add_form()

        self.page.locator("#select2-TrainerSpecializationEnumId-container").click()
        self.page.get_by_role("treeitem", name=specialization, exact=True).click()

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
        self.page.get_by_role("button", name="Save & Close").click()
        wait_for_page_load(self.page)

    def expect_trainer_exists(self, search_term: str) -> None:
        expect(self.page).to_have_url(
            re.compile(r"generaltrainermaster/list", re.IGNORECASE),
            timeout=20000,
        )
        search_box = self.page.locator("#DataTables_SearchById")
        expect(search_box).to_be_visible(timeout=15000)
        search_box.fill(search_term)
        self.page.locator("#DataTables_SearchButton").click()
        wait_for_page_load(self.page)
        expect(
            self.page.get_by_text(search_term, exact=False).first
        ).to_be_visible(timeout=15000)
