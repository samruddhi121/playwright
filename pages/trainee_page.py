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
        