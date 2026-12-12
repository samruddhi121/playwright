import re

from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect
from utils.helper import accept_terms_dialog
from utils.test_data import BASE_URL, USERS


class TraineePage:

    def __init__(self, page: Page) -> None:
        self.page = page

    def expect_trainee_page_visible(self) -> None:
        expect(self.page.locator("#ShowDataId")).to_be_visible(timeout=15000)

    def filter_by_trainer(self, trainer_name: str) -> None:
        trainer_filter = self.page.locator("#SelectedParameter1")
        expect(trainer_filter).to_be_visible(timeout=10000)
        trainer_filter.select_option(label=trainer_name)
        self.page.locator("#ShowDataId").click()
        expect(self.page.locator("table tbody tr").first).to_be_visible(timeout=15000)

    def open_toggle_dropdown(self) -> None:
        toggle = self.page.get_by_role("button", name=re.compile("Toggle Dropdown", re.IGNORECASE))
        expect(toggle).to_be_visible(timeout=10000)
        toggle.click()

    def expect_toggle_dropdown_visible(self) -> None:
        toggle = self.page.get_by_role("button", name=re.compile("Toggle Dropdown", re.IGNORECASE))
        expect(toggle).to_be_visible(timeout=10000)

    # ============================================================
    # LOGIN
    # ============================================================

    def login(self) -> None:

        self.page.goto(
            BASE_URL,
            wait_until="domcontentloaded",
            timeout=60000
        )

        self.page.get_by_role(
            "textbox",
            name="Email Address/Username *"
        ).fill(
            USERS["admin"]["email"]
        )

        self.page.get_by_role(
            "textbox",
            name="Password *"
        ).fill(
            USERS["admin"]["password"]
        )

        self.page.get_by_role(
            "button",
            name="Log In "
        ).click(
            no_wait_after=True
        )

        expect(
            self.page.get_by_role(
                "link",
                name=" Trainee Details "
            )
        ).to_be_visible(
            timeout=30000
        )

    # ============================================================
    # OPEN JOINING CODE LIST
    # ============================================================

    def open_joining_code_list(self) -> None:
        self.page.goto(
            f"{BASE_URL}dbtmorganisationcentrewisejoiningcode/traineelist",
            wait_until="domcontentloaded",
        )
        self.page.wait_for_load_state("networkidle")

        self.page.locator("#SelectedParameter2").select_option(label="Available")
        self.page.locator("#ShowDataId").click()
        self.page.wait_for_load_state("networkidle")

    def get_first_joining_code(self) -> str:
        rows = self.page.locator("table tbody tr")
        for index in range(rows.count()):
            row = rows.nth(index)
            row_text = row.inner_text().strip().lower()
            if (
                not row_text
                or "no data" in row_text
                or "no matching" in row_text
            ):
                continue

            joining_code = row.locator("td").first.inner_text().strip()
            if joining_code:
                return joining_code

        raise RuntimeError(
            "No available trainee joining code was found. Create one before running free registration."
        )

    # ============================================================
    # TYPE 4 - FREE REGISTRATION
    # ============================================================

    # ============================================================
    # LOGOUT
    # ============================================================

    def logout(self) -> None:

        # Open user menu
        self.page.get_by_role(
            "button",
            name="Tia Agrawal TA"
        ).click()

        # Click Logout
        self.page.get_by_role(
            "link",
            name="Logout"
        ).click()

        self.page.wait_for_load_state(
            "domcontentloaded"
        )

    # ============================================================
    # OPEN FREE REGISTRATION
    # ============================================================

    def open_free_registration(self) -> None:

        # Click Free Register
        self.page.get_by_role(
            "link",
            name="Free Register"
        ).click()  

        # Click Trainee Registration tab
        self.page.get_by_role(
            "tab",
            name="Trainee Registration"
        ).click()

        # Wait for Joining Code field
        expect(
            self.page.get_by_role(
                "textbox",
                name="Joining Code *"
            )
        ).to_be_visible(
            timeout=10000
        )


    # ============================================================
    # ENTER JOINING CODE AND CLICK JOIN
    # ============================================================

    def enter_joining_code(
        self,
        joining_code: str
    ) -> None:

        joining_code_box = self.page.get_by_role(
            "textbox",
            name="Joining Code *"
        )

        expect(
            joining_code_box
        ).to_be_visible(
            timeout=10000
        )

        # Enter captured joining code
        joining_code_box.fill(
            joining_code
        )

        # Join button
        join_button = self.page.get_by_role(
            "button",
            name="Join"
        )

        expect(
            join_button
        ).to_be_visible(
            timeout=10000
        )

        expect(
            join_button
        ).to_be_enabled(
            timeout=10000
        )

        self.page.wait_for_timeout(
            500
        )

        # Automatically click Join
        join_button.click()

        self.page.wait_for_load_state(
            "domcontentloaded"
        )
        expect(self.page.locator("#PersonTitle")).to_be_visible(timeout=15000)


    # ============================================================
    # COMPLETE FREE REGISTRATION
    # ============================================================

    def complete_free_registration(
        self,
        title: str,
        first_name: str,
        last_name: str,
        display_name: str,
        gender: str,
        email: str,
        mobile: str
    ) -> None:

        # --------------------------------------------------------
        # Title
        # --------------------------------------------------------

        self.page.locator(
            "#PersonTitle"
        ).select_option(
            label=title
        )


        # --------------------------------------------------------
        # First Name
        # --------------------------------------------------------

        self.page.get_by_role(
            "textbox",
            name=re.compile(r"First Name", re.IGNORECASE)
        ).fill(
            first_name
        )


        # --------------------------------------------------------
        # Last Name
        # --------------------------------------------------------

        self.page.get_by_role(
            "textbox",
            name="Last Name *"
        ).fill(
            last_name
        )


        # --------------------------------------------------------
        # Display Name
        # --------------------------------------------------------

        self.page.get_by_role(
            "textbox",
            name="Display Name"
        ).fill(
            display_name
        )


        # --------------------------------------------------------
        # Gender
        # --------------------------------------------------------

        self.page.get_by_label(
            "Gender"
        ).select_option(
            "2"
        )


        # --------------------------------------------------------
        # Date Of Birth
        # --------------------------------------------------------

        dob = self.page.get_by_role(
            "textbox",
            name="Date Of Birth *"
        )

        dob.scroll_into_view_if_needed()

        dob.click()

        self.page.get_by_label(
            "Select year"
        ).select_option(
            "2009"
        )

        self.page.get_by_role(
            "link",
            name="9",
            exact=True
        ).click()


        # --------------------------------------------------------
        # Weight
        # --------------------------------------------------------

        self.page.get_by_role(
            "textbox",
            name="Weight(kg) *"
        ).fill(
            "67"
        )


        # --------------------------------------------------------
        # Height
        # --------------------------------------------------------

        self.page.get_by_role(
            "textbox",
            name="Height(cm) *"
        ).fill(
            "145"
        )


        # --------------------------------------------------------
        # Specialization
        # --------------------------------------------------------

        self.page.get_by_label(
            "Specialization"
        ).select_option(
            "341"
        )


        # --------------------------------------------------------
        # Email
        # --------------------------------------------------------

        self.page.get_by_role(
            "textbox",
            name="Email Address *"
        ).fill(
            email
        )


        # --------------------------------------------------------
        # Calling Code
        # --------------------------------------------------------

        self.page.get_by_label(
            "Calling Code"
        ).select_option(
            "+91"
        )


        # --------------------------------------------------------
        # Mobile
        # --------------------------------------------------------

        self.page.get_by_role(
            "textbox",
            name="Mobile Number *"
        ).fill(
            mobile
        )


        # --------------------------------------------------------
        # Password
        # --------------------------------------------------------

        password = self.page.get_by_role(
            "textbox",
            name="Password *",
            exact=True
        )
        if password.is_visible():
            password.fill("User@123")
        confirm_password = self.page.get_by_role(
            "textbox",
            name="Confirm Password *"
        )
        if confirm_password.is_visible():
            confirm_password.fill("User@123")


        # --------------------------------------------------------
        # Terms and Conditions
        # --------------------------------------------------------

        terms = self.page.locator(
            "#IsTermsAndCondition"
        )

        terms.scroll_into_view_if_needed()

        self.page.wait_for_timeout(
            500
        )

        terms.click(
            force=True
        )

        agree_button = self.page.get_by_text(
            "I Agree",
            exact=True
        )

        expect(
            agree_button
        ).to_be_visible(
            timeout=10000
        )

        agree_button.click()


        # --------------------------------------------------------
        # Register
        # --------------------------------------------------------

        register_button = self.page.get_by_role(
            "button",
            name="Register "
        )

        expect(
            register_button
        ).to_be_visible(
            timeout=10000
        )

        register_button.click()


        # --------------------------------------------------------
        # Verify returned to Login page
        # --------------------------------------------------------

        expect(
            self.page.get_by_role(
                "textbox",
                name="Email Address/Username *"
            )
        ).to_be_visible(
            timeout=15000
        )
        # ============================================================
    # ADD TRAINEE FROM FIRST JOINING CODE ROW
    # ============================================================

    def click_first_row_add_trainee(self) -> None:
        attempted_links: set[str] = set()
        first_name = self.page.get_by_role(
            "textbox",
            name=re.compile(r"First Name", re.IGNORECASE),
        )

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
                    expect(first_name).to_be_visible(timeout=10000)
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

    # ============================================================
    # TYPE 1 - JOINING CODE
    # ============================================================

    def click_add_trainee(self) -> None:

        self.open_joining_code_list()

        self.click_first_row_add_trainee()

    # ============================================================
    # TITLE
    # ============================================================

    def select_title(
        self,
        title: str
    ) -> None:

        self.page.get_by_role(
            "combobox",
            name="---------Select----------"
        ).first.click()

        self.page.get_by_role(
            "treeitem",
            name=title,
            exact=True
        ).click()

    # ============================================================
    # BASIC DETAILS
    # ============================================================

    def enter_basic_details(
        self,
        first_name: str,
        last_name: str,
        display_name: str
    ) -> None:

        self.page.get_by_role(
            "textbox",
            name=re.compile(r"First Name", re.IGNORECASE)
        ).fill(first_name)

        self.page.get_by_role(
            "textbox",
            name="Last Name *"
        ).fill(last_name)

        self.page.get_by_role(
            "textbox",
            name="Display Name"
        ).fill(display_name)

    # ============================================================
    # GENDER
    # ============================================================

    def select_gender(
        self,
        gender: str
    ) -> None:

        self.page.locator(
            "#select2-GenderEnumId-container"
        ).click()

        self.page.get_by_role(
            "treeitem",
            name=gender,
            exact=True
        ).click()

    # ============================================================
    # DATE OF BIRTH
    # ============================================================

    def enter_date_of_birth(self) -> None:

        self.page.get_by_role(
            "textbox",
            name="Date Of Birth *"
        ).click()

        self.page.get_by_label(
            "Select year"
        ).select_option(
            "2000"
        )

        self.page.get_by_role(
            "link",
            name="1",
            exact=True
        ).first.click()

    # ============================================================
    # BODY DETAILS
    # ============================================================

    def enter_body_details(
        self,
        weight: str,
        height: str
    ) -> None:

        self.page.get_by_role(
            "textbox",
            name="Weight(kg) *"
        ).fill(weight)

        self.page.get_by_role(
            "textbox",
            name="Height(cm) *"
        ).fill(height)

    # ============================================================
    # SPECIALIZATION
    # ============================================================

    def select_specialization(
        self,
        specialization: str
    ) -> None:

        self.page.locator(
            "#select2-SpecializationEnumId-container"
        ).click()

        self.page.get_by_role(
            "treeitem",
            name=specialization,
            exact=True
        ).click()

    # ============================================================
    # EMAIL
    # ============================================================

    def enter_email(
        self,
        email: str
    ) -> None:

        self.page.get_by_role(
            "textbox",
            name="Email Address *"
        ).fill(
            email
        )

    # ============================================================
    # CALLING CODE
    # ============================================================

    def select_calling_code(self) -> None:

        calling_code = self.page.locator(
            "#CallingCode"
        )

        expect(
            calling_code
        ).to_be_attached(
            timeout=10000
        )

        calling_code.select_option(
            label="+91"
        )

    # ============================================================
    # MOBILE
    # ============================================================

    def enter_mobile(
        self,
        mobile: str
    ) -> None:

        self.page.get_by_role(
            "textbox",
            name="Mobile Number *"
        ).fill(
            mobile
        )

    # ============================================================
    # TERMS
    # ============================================================

    def accept_terms(self) -> None:
        accept_terms_dialog(self.page)

    # ============================================================
    # SAVE
    # ============================================================

    def save_trainee(self) -> None:

        self.page.get_by_role(
            "button",
            name="Save & Close"
        ).click()

    # ============================================================
    # BATCH USER
    # ============================================================

    def select_batch_user(self) -> None:
        self.page.get_by_role(
            "radio",
            name="Batch User"
        ).check()

    def select_camp_user(self) -> None:
        self.page.get_by_role(
            "radio",
            name="Camp User"
        ).check()

    # ============================================================
    # COMPLETE TYPE 1
    # ============================================================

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

        self.select_title(
            title
        )

        self.enter_basic_details(
            first_name,
            last_name,
            display_name
        )

        self.select_gender(
            gender
        )

        self.enter_date_of_birth()

        self.enter_body_details(
            weight,
            height
        )

        self.select_specialization(
            specialization
        )

        self.enter_email(
            email
        )

        self.select_calling_code()

        self.enter_mobile(
            mobile
        )

        self.accept_terms()

        self.save_trainee()

        if user_type == "Batch User":
            self.select_batch_user()
        else:
            self.select_camp_user()

        self.save_trainee()

    # ============================================================
    # SEARCH TRAINEE
    # ============================================================

    def search_trainee(self, search_term: str) -> None:
        search_box = self.page.locator("#DataTables_SearchById")

        expect(search_box).to_be_visible(timeout=15000)

        search_box.click()
        search_box.fill("")
        search_box.press_sequentially(search_term, delay=50)

        self.page.locator("#DataTables_SearchButton").click()

        self.page.wait_for_timeout(3000)

    def expect_trainee_saved(self, search_term: str) -> None:
        self.page.goto(f"{BASE_URL}dbtmtraineedetails/list")
        self.page.wait_for_load_state("domcontentloaded")
        self.search_trainee(search_term)
        self.expect_trainee_exists(search_term)

    def expect_trainee_exists(self, search_term: str) -> None:
        trainee = self.page.get_by_text(search_term, exact=False).first

        expect(trainee).to_be_visible(timeout=15000)

        # ============================================================
    # TYPE 2 - ADD TRAINEE BUTTON FROM TRAINEE LIST
    # ============================================================

    def click_add_trainee_from_trainee_list(
        self
    ) -> None:

        # Open Trainee Details
        trainee_details = self.page.get_by_role(
            "link",
            name=" Trainee Details "
        )

        expect(
            trainee_details
        ).to_be_visible(
            timeout=10000
        )

        trainee_details.click()

        # Open Trainees
        trainees_link = self.page.get_by_role(
            "link",
            name=" Trainees"
        )

        expect(
            trainees_link
        ).to_be_visible(
            timeout=10000
        )

        trainees_link.click()
        self.page.wait_for_load_state("networkidle")

        # Click Add Trainee button
        add_trainee_button = self.page.get_by_role(
            "link",
            name="Add Trainee"
        )

        expect(
            add_trainee_button
        ).to_be_visible(
            timeout=10000
        )

        add_trainee_button.click(no_wait_after=True)

        # Wait for registration form
        expect(
            self.page.get_by_role(
                "textbox",
                name=re.compile(r"First Name", re.IGNORECASE)
            )
        ).to_be_visible(
            timeout=30000
        )

    # ============================================================
    # TYPE 3 - BULK TRAINEE UPLOAD
    # ============================================================

    def open_upload_trainee(self) -> None:

        upload_button = self.page.get_by_role(
            "link",
            name=" Upload Trainee"
        )

        expect(
            upload_button
        ).to_be_visible(
            timeout=10000
        )

        upload_button.click()
        upload_dialog = self.page.locator("#TraineeContentId")
        expect(upload_dialog).to_be_visible(timeout=15000)
        expect(
            upload_dialog.get_by_role(
                "button",
                name=re.compile(r"Download Template", re.IGNORECASE),
            )
        ).to_be_visible(timeout=15000)

    # ============================================================
    # DOWNLOAD EXCEL TEMPLATE
    # ============================================================

    def download_upload_template(
        self,
        trainee_count: int = 2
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

        # Enter number of trainees
        count_box = self.page.get_by_role(
            "textbox",
            name="Enter number of trainees"
        )

        expect(
            count_box
        ).to_be_visible(
            timeout=10000
        )

        count_box.fill(
            str(trainee_count)
        )

        # Select trainer
        trainer_dropdown = self.page.locator(
            "#select2-GeneralTrainerMasterId-container"
        )

        expect(
            trainer_dropdown
        ).to_be_visible(
            timeout=10000
        )

        trainer_dropdown.click()

        self.page.get_by_role(
            "treeitem",
            name="Tia Agrawal (Self)",
            exact=True
        ).click()

        # Download template
        with self.page.expect_download() as download_info:

            template_dialog.get_by_role(
                "button",
                name=re.compile(r"Download Template", re.IGNORECASE),
            ).first.click()

        download = download_info.value

        template_path = download.path()

        if template_path is None:
            raise RuntimeError(
                "Excel template download path was not created."
            )

        return str(
            template_path
        )

    # ============================================================
    # PREPARE EXCEL FILE
    # ============================================================

    def prepare_bulk_trainee_excel(
        self,
        template_path: str,
        output_path: str
    ) -> str:

        from utils.trainee_excel import (
            prepare_trainee_excel
        )

        prepare_trainee_excel(
            template_path,
            output_path
        )

        return output_path

    # ============================================================
    # UPLOAD COMPLETED EXCEL
    # ============================================================

    def upload_trainee_excel(
        self,
        file_path: str
    ) -> None:

        file_input = self.page.locator(
            'input[type="file"]'
        )

        file_input.set_input_files(
            file_path
        )

        self.page.get_by_role(
            "button",
            name="Upload File"
        ).click()

    # ============================================================
    # COMPLETE TYPE 3 BULK UPLOAD
    # ============================================================

    def add_trainee_using_excel(
        self,
        output_file_path: str,
        trainee_count: int = 2
    ) -> None:

        # Open Upload Trainee popup
        self.open_upload_trainee()

        # Download generated template
        template_path = (
            self.download_upload_template(
                trainee_count
            )
        )

        # Prepare Excel with trainee data
        self.prepare_bulk_trainee_excel(
            template_path,
            output_file_path
        )

        # Upload completed Excel
        self.upload_trainee_excel(
            output_file_path
        )

        # Allow application to process upload
        self.page.wait_for_timeout(
            3000
        )
