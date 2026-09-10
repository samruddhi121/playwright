from playwright.sync_api import Page, expect


class TraineePage:

    def __init__(self, page: Page) -> None:
        self.page = page

    # ============================================================
    # LOGIN
    # ============================================================

    def login(self) -> None:

        self.page.goto(
            "http://dbtm-stage-admin.coditech.co.in/"
        )

        self.page.get_by_role(
            "textbox",
            name="Email Address/Username *"
        ).fill(
            "gajendrapardhi18@yopmail.com"
        )

        self.page.get_by_role(
            "textbox",
            name="Password *"
        ).fill(
            "User@123"
        )

        self.page.get_by_role(
            "button",
            name="Log In "
        ).click()

        self.page.wait_for_load_state(
            "domcontentloaded"
        )

    # ============================================================
    # OPEN JOINING CODE LIST
    # ============================================================

    def open_joining_code_list(self) -> None:

        # EXACTLY from your working Codegen
        self.page.get_by_role(
            "link",
            name=" Trainee Details "
        ).click()

        self.page.get_by_role(
            "link",
            name=" Trainee Joining Code"
        ).click()

        self.page.wait_for_load_state(
            "domcontentloaded"
        )

    # ============================================================
    # ADD TRAINEE FROM FIRST ROW
    # ============================================================

    def click_first_row_add_trainee(self) -> None:

        # Don't use the trainee name.
        # It changes from row to row.

        first_row = self.page.get_by_role(
            "row"
        ).nth(1)

        expect(
            first_row
        ).to_be_visible(
            timeout=30000
        )

        # Your Codegen showed the second link
        # in the row is the Add Trainee button.
        add_button = first_row.get_by_role(
            "link"
        ).nth(1)

        expect(
            add_button
        ).to_be_visible(
            timeout=30000
        )

        add_button.click()

        self.page.wait_for_load_state(
            "domcontentloaded"
        )

    # ============================================================
    # MAIN ADD TRAINEE FLOW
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
            name="First Name *"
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
        ).fill(email)

    # ============================================================
    # CALLING CODE
    # ============================================================

    def select_calling_code(self) -> None:
        calling_code = self.page.locator("#CallingCode")

        expect(calling_code).to_be_attached(timeout=10000)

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
        ).fill(mobile)

    # ============================================================
    # TERMS
    # ============================================================

    def accept_terms(self) -> None:
    # Scroll to Terms & Conditions section
        terms = self.page.locator("#IsTermsAndCondition")

        terms.scroll_into_view_if_needed()
        self.page.wait_for_timeout(500)

    # Click the checkbox normally.
    # The application opens the Terms & Conditions modal.
        terms.click(force=True)

    # Wait for the Terms & Conditions modal
        modal = self.page.locator("#AddTermsAndConditionsContentId")

        modal.wait_for(state="visible", timeout=10000)

    # Click "I Agree" inside the modal
        agree_button = self.page.locator("#AcceptedTermsAndConditions")

        agree_button.wait_for(state="visible", timeout=10000)
        agree_button.click()

    # Give the application time to update the checkbox
        self.page.wait_for_timeout(500)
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
        mobile: str
    ) -> None:

        self.select_title(title)

        self.enter_basic_details(
            first_name,
            last_name,
            display_name
        )

        self.select_gender(gender)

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

        self.select_batch_user()

        self.save_trainee()
    def search_trainee(self, trainee_name: str) -> None:

        # Open Trainee Details
        self.page.get_by_role(
            "link",
            name=" Trainee Details "
        ).click()

        # Open Trainees
        self.page.get_by_role(
            "link",
            name=" Trainees"
        ).click()

        # Search trainee
        search_box = self.page.locator(
            "#DataTables_SearchById"
        )

        expect(
            search_box
        ).to_be_visible(timeout=10000)

        search_box.fill(
            trainee_name
        )

        search_box.press(
            "Enter"
        )


    def expect_trainee_exists(
        self,
        trainee_name: str
    ) -> None:

        expect(
            self.page.get_by_text(
                trainee_name,
                exact=False
            ).first
        ).to_be_visible(timeout=10000)
    def click_add_trainee_from_trainee_list(self) -> None:
    # Open Trainee Details
        trainee_details = self.page.get_by_role(
        "link",
        name=" Trainee Details "
    )

        trainee_details.click()

    # Open Trainees
        trainees_link = self.page.get_by_role(
        "link",
        name=" Trainees"
    )

        trainees_link.click()

    # Click Add Trainee button on Trainee List
        add_trainee_button = self.page.get_by_role(
        "link",
        name=" Add Trainee"
    )

        expect(
            add_trainee_button
    ).to_be_visible(timeout=10000)

        add_trainee_button.click()

    # Wait for registration form
        expect(
                self.page.get_by_role(
            "textbox",
            name="First Name *"
        )
    ).to_be_visible(timeout=10000)   
    
        # ============================================================
    # TYPE 3 - BULK TRAINEE UPLOAD
    # ============================================================

    def open_upload_trainee(self) -> None:
        """Open Upload Trainee popup from Trainee List."""

        upload_button = self.page.get_by_role(
            "link",
            name=" Upload Trainee"
        )

        expect(
            upload_button
        ).to_be_visible(timeout=10000)

        upload_button.click()

    # ============================================================
    # DOWNLOAD EXCEL TEMPLATE
    # ============================================================

    def download_upload_template(
        self,
        trainee_count: int = 2
    ) -> str:
        """
        Enter trainee count, select trainer
        and download the Excel template.
        """

        # Enter number of trainees
        count_box = self.page.get_by_role(
            "textbox",
            name="Enter number of trainees"
        )

        expect(
            count_box
        ).to_be_visible(timeout=10000)

        count_box.fill(
            str(trainee_count)
        )

        # Select trainer
        trainer_dropdown = self.page.get_by_role(
            "combobox",
            name="Aniket Garg"
        )

        trainer_dropdown.click()

        self.page.get_by_role(
            "treeitem",
            name="Gajendra Pardhi (Self)",
            exact=True
        ).click()

        # Download template
        with self.page.expect_download() as download_info:

            self.page.locator(
                "#DownloadTemplateContentId"
            ).get_by_role(
                "button",
                name="Download Template"
            ).click()

        download = download_info.value

        template_path = download.path()

        if template_path is None:
            raise RuntimeError(
                "Excel template download path was not created."
            )

        return str(template_path)

    # ============================================================
    # PREPARE EXCEL FILE
    # ============================================================

    def prepare_bulk_trainee_excel(
        self,
        template_path: str,
        output_path: str
    ) -> str:
        """
        Fill the downloaded Excel template
        using the Excel utility.
        """

        from utils.trainee_excel import prepare_trainee_excel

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
        """Upload completed trainee Excel file."""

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
        """
        Complete Type 3 trainee registration:

        Trainee List
        -> Upload Trainee
        -> Enter count
        -> Select trainer
        -> Download template
        -> Prepare Excel
        -> Upload Excel
        """

        # Open Upload Trainee popup
        self.open_upload_trainee()

        # Download generated template
        template_path = self.download_upload_template(
            trainee_count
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
        self.page.wait_for_timeout(3000)