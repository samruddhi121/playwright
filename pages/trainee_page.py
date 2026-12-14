from __future__ import annotations

from datetime import date
from pathlib import Path
import re

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect

from pages.base_page import BasePage
from utils.helper import accept_terms_dialog, select_native_option_case_insensitive
from utils.test_data import DEFAULT_TRAINER_SELF_NAME
from utils.trainee_excel import prepare_trainee_excel


class TraineePage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)

    @property
    def first_name_input(self):
        return self.page.get_by_role(
            "textbox",
            name=re.compile(r"First Name", re.IGNORECASE),
        )

    def expect_trainee_page_visible(self) -> None:
        expect(self.page).to_have_url(
            re.compile(r"/dbtmtraineedetails/list(?:\?|$)", re.IGNORECASE),
            timeout=20000,
        )
        for locator in (
            self.page.locator("#SelectedParameter1"),
            self.page.locator("#ShowDataId"),
            self.page.locator("table"),
        ):
            expect(locator).to_be_visible(timeout=15000)

    def filter_by_trainer(self, trainer_name: str) -> None:
        trainer_filter = self.page.locator("#SelectedParameter1")
        expect(trainer_filter).to_be_visible(timeout=10000)
        trainer_filter.select_option(label=trainer_name)
        self.page.locator("#ShowDataId").click()
        self.expect_table_has_rows(timeout=15000)

    # ── Joining Code List & Type 1 Registration ───────────────────────────────
    def open_joining_code_list(self) -> None:
        self.goto_path("dbtmorganisationcentrewisejoiningcode/traineelist")
        self.wait_for_network_idle()
        self.select_status_filter_and_show("Available")

    def get_first_joining_code(self) -> str:
        rows = self.page.locator("table tbody tr")
        for index in range(rows.count()):
            row = rows.nth(index)
            row_text = row.inner_text().strip()
            if not row_text or self._EMPTY_TABLE_PATTERN.search(row_text):
                continue
            joining_code = row.locator("td").first.inner_text().strip()
            if joining_code:
                return joining_code

        raise RuntimeError(
            "No available trainee joining code was found. Create one before "
            "running free registration."
        )

    def click_first_row_add_trainee(self) -> None:
        attempted_links: set[str] = set()

        for _ in range(10):
            rows = self.page.locator("table tbody tr")
            expect(rows.first).to_be_visible(timeout=45000)
            retried_list = False

            for index in range(rows.count()):
                add_link = rows.nth(index).get_by_role("link").nth(1)
                if add_link.count() == 0:
                    continue
                href = add_link.get_attribute("href") or ""
                if not href or href in attempted_links:
                    continue

                add_link.click(no_wait_after=True)
                try:
                    expect(self.first_name_input).to_be_visible(timeout=10000)
                    return
                except AssertionError as error:
                    if "currently being used by another user" not in (
                        self.page.locator("body").inner_text().casefold()
                    ):
                        raise AssertionError(
                            "The trainee joining-code action did not open the "
                            "registration form."
                        ) from error

                attempted_links.add(href)
                self.open_joining_code_list()
                retried_list = True
                break

            if not retried_list:
                raise AssertionError(
                    "No available trainee joining code opened the registration form."
                )

        raise PlaywrightTimeoutError(
            "All available trainee joining codes were reported as in use."
        )

    def click_add_trainee(self) -> None:
        self.open_joining_code_list()
        self.click_first_row_add_trainee()

    # ── Type 2: Add Trainee From Trainee List ─────────────────────────────────
    def click_add_trainee_from_trainee_list(self) -> None:
        self.goto_path("dbtmtraineedetails/list")
        self.wait_for_network_idle()

        add_trainee_button = self.page.get_by_role("link", name="Add Trainee")
        expect(add_trainee_button).to_be_visible(timeout=15000)
        add_trainee_button.click(no_wait_after=True)
        expect(self.first_name_input).to_be_visible(timeout=30000)

    # ── Type 1 / Type 2 Form Actions ──────────────────────────────────────────
    def select_title(self, title: str) -> None:
        self.page.get_by_role(
            "combobox",
            name="---------Select----------",
        ).first.click()
        self.page.get_by_role("treeitem", name=title, exact=True).click()

    def enter_basic_details(
        self,
        first_name: str,
        last_name: str,
        display_name: str,
    ) -> None:
        self.first_name_input.fill(first_name)
        self.page.get_by_role("textbox", name="Last Name *").fill(last_name)
        self.page.get_by_role("textbox", name="Display Name").fill(display_name)

    def select_gender(self, gender: str) -> None:
        self.select_select2_option("#select2-GenderEnumId-container", gender)

    def enter_date_of_birth(self, dob: date = date(2000, 1, 1)) -> None:
        self.select_datepicker_date("Date Of Birth *", dob, verify_value=False)

    def enter_body_details(self, weight: str, height: str) -> None:
        self.page.get_by_role("textbox", name="Weight(kg) *").fill(weight)
        self.page.get_by_role("textbox", name="Height(cm) *").fill(height)

    def select_specialization(self, specialization: str) -> None:
        self.select_select2_option(
            "#select2-SpecializationEnumId-container",
            specialization,
        )

    def enter_email(self, email: str) -> None:
        self.page.get_by_role("textbox", name="Email Address *").fill(email)

    def select_calling_code(self, code: str = "+91") -> None:
        calling_code = self.page.locator("#CallingCode")
        expect(calling_code).to_be_attached(timeout=10000)
        calling_code.select_option(label=code)

    def enter_mobile(self, mobile: str) -> None:
        self.page.get_by_role("textbox", name="Mobile Number *").fill(mobile)

    def accept_terms(self) -> None:
        accept_terms_dialog(self.page)

    def save_trainee(self) -> None:
        self.click_save_and_close()

    def select_batch_user(self) -> None:
        self.page.get_by_role("radio", name="Batch User").check()

    def select_camp_user(self) -> None:
        self.page.get_by_role("radio", name="Camp User").check()

    def complete_type_1_trainee(
        self,
        title: str,
        first_name: str,
        last_name: str,
        display_name: str,
        gender: str,
        weight: str,
        height: str,
        specialization: str,
        email: str,
        mobile: str,
        user_type: str = "Batch User",
    ) -> None:
        if user_type not in {"Batch User", "Camp User"}:
            raise ValueError(f"Unsupported trainee user type: {user_type}")

        self.select_title(title)
        self.enter_basic_details(first_name, last_name, display_name)
        self.select_gender(gender)
        self.enter_date_of_birth()
        self.enter_body_details(weight, height)
        self.select_specialization(specialization)
        self.enter_email(email)
        self.select_calling_code()
        self.enter_mobile(mobile)
        self.accept_terms()
        self.save_trainee()

        if user_type == "Batch User":
            self.select_batch_user()
        else:
            self.select_camp_user()
        self.save_trainee()

    # ── Type 4: Public Free Registration ──────────────────────────────────────
    def open_free_registration(self) -> None:
        self.page.get_by_role(
            "link",
            name=re.compile(r"Free Register", re.IGNORECASE),
        ).click()
        self.page.get_by_role("tab", name="Trainee Registration").click()
        expect(
            self.page.get_by_role("textbox", name="Joining Code *")
        ).to_be_visible(timeout=10000)

    def enter_joining_code(self, joining_code: str) -> None:
        joining_code_box = self.page.get_by_role("textbox", name="Joining Code *")
        expect(joining_code_box).to_be_visible(timeout=10000)
        joining_code_box.fill(joining_code)

        join_button = self.page.get_by_role("button", name="Join")
        expect(join_button).to_be_visible(timeout=10000)
        expect(join_button).to_be_enabled(timeout=10000)
        join_button.click()
        self.page.wait_for_load_state("domcontentloaded")
        expect(self.page.locator("#PersonTitle")).to_be_visible(timeout=15000)

    def complete_free_registration(
        self,
        title: str,
        first_name: str,
        last_name: str,
        display_name: str,
        gender: str,
        email: str,
        mobile: str,
        *,
        weight: str = "67",
        height: str = "145",
        specialization: str = "Cricket-Right Hand Batsman & Wicketkeeper",
        password: str = "User@123",
        dob: date = date(2009, 1, 9),
    ) -> None:
        self.page.locator("#PersonTitle").select_option(label=title)
        self.enter_basic_details(first_name, last_name, display_name)
        select_native_option_case_insensitive(
            self.page.get_by_label("Gender"),
            gender,
        )
        self.select_datepicker_date("Date Of Birth *", dob, verify_value=False)
        self.enter_body_details(weight, height)
        select_native_option_case_insensitive(
            self.page.get_by_label("Specialization"),
            specialization,
        )
        self.enter_email(email)
        self.page.get_by_label("Calling Code").select_option(label="+91")
        self.enter_mobile(mobile)

        password_input = self.page.get_by_role(
            "textbox",
            name="Password *",
            exact=True,
        )
        if password_input.is_visible():
            password_input.fill(password)
        confirm_password = self.page.get_by_role(
            "textbox",
            name="Confirm Password *",
        )
        if confirm_password.is_visible():
            confirm_password.fill(password)

        self.accept_terms()
        register_button = self.page.get_by_role(
            "button",
            name=re.compile(r"^Register\b", re.IGNORECASE),
        )
        expect(register_button).to_be_visible(timeout=10000)
        register_button.click()

        expect(
            self.page.get_by_role("textbox", name="Email Address/Username *")
        ).to_be_visible(timeout=15000)

    # ── Search & Verification ─────────────────────────────────────────────────
    def search_trainee(self, search_term: str) -> None:
        self.search_table(search_term)

    def expect_trainee_saved(self, search_term: str) -> None:
        self.goto_path("dbtmtraineedetails/list")
        self.search_trainee(search_term)
        self.expect_trainee_exists(search_term)

    def expect_trainee_exists(self, search_term: str) -> None:
        self.expect_text_in_table(search_term, exact=False, timeout=15000)

    # ── Type 3: Bulk Trainee Upload ───────────────────────────────────────────
    def open_upload_trainee(self) -> None:
        upload_button = self.page.get_by_role(
            "link",
            name=re.compile(r"Upload Trainee", re.IGNORECASE),
        )
        expect(upload_button).to_be_visible(timeout=10000)
        upload_button.click()

        upload_dialog = self.page.locator("#TraineeContentId")
        expect(upload_dialog).to_be_visible(timeout=15000)
        expect(
            upload_dialog.get_by_role(
                "button",
                name=re.compile(r"Download Template", re.IGNORECASE),
            )
        ).to_be_visible(timeout=15000)

    def download_upload_template(
        self,
        trainee_count: int = 2,
        *,
        trainer_option: str = DEFAULT_TRAINER_SELF_NAME,
        save_to: str | Path | None = None,
    ) -> str:
        upload_dialog = self.page.locator("#TraineeContentId")
        download_template_button = upload_dialog.get_by_role(
            "button",
            name=re.compile(r"Download Template", re.IGNORECASE),
        )
        expect(download_template_button).to_be_visible(timeout=10000)
        download_template_button.click()

        template_dialog = self.page.locator("#DownloadTemplateContentId")
        expect(template_dialog).to_be_visible(timeout=15000)

        count_box = self.page.get_by_role(
            "textbox",
            name="Enter number of trainees",
        )
        expect(count_box).to_be_visible(timeout=10000)
        count_box.fill(str(trainee_count))

        self.select_select2_option(
            "#select2-GeneralTrainerMasterId-container",
            trainer_option,
        )

        with self.page.expect_download(timeout=60000) as download_info:
            template_dialog.get_by_role(
                "button",
                name=re.compile(r"Download Template", re.IGNORECASE),
            ).first.click()

        download = download_info.value
        if save_to is not None:
            destination = Path(save_to)
            destination.parent.mkdir(parents=True, exist_ok=True)
            download.save_as(str(destination))
            return str(destination)

        template_path = download.path()
        if template_path is None:
            raise RuntimeError("Excel template download path was not created.")
        xlsx_path = Path(template_path).with_suffix(".xlsx")
        Path(template_path).replace(xlsx_path)
        return str(xlsx_path)

    def upload_trainee_excel(self, file_path: str) -> None:
        file_input = self.page.locator("#TraineeFile")
        if file_input.count() == 0:
            file_input = self.page.locator('input[type="file"]')
        file_input.set_input_files(file_path)

        upload_btn = self.page.get_by_role(
            "button",
            name=re.compile(r"Upload File", re.IGNORECASE),
        )
        expect(upload_btn).to_be_enabled(timeout=10000)
        upload_btn.click()
        self.wait_for_network_idle()

    def add_trainee_using_excel(
        self,
        output_file_path: str,
        trainee_count: int = 2,
        *,
        trainer_option: str = DEFAULT_TRAINER_SELF_NAME,
    ) -> str:
        self.open_upload_trainee()
        template_path = self.download_upload_template(
            trainee_count,
            trainer_option=trainer_option,
        )
        prepared_path = prepare_trainee_excel(
            template_path,
            output_file_path,
            count=trainee_count,
        )
        self.upload_trainee_excel(prepared_path)
        return prepared_path
