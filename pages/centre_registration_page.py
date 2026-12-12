import re
from uuid import uuid4

from playwright.sync_api import Locator, Page, expect

from utils.helper import accept_terms_dialog, wait_for_page_load
from utils.test_data import BASE_URL


class CentreRegistrationPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    @property
    def device_serial_input(self):
        return self.page.get_by_role("textbox", name="Device Serial Code *")

    @property
    def centre_name_input(self):
        return self.page.get_by_role("textbox", name="Centre Name *")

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

    @property
    def address_input(self):
        return self.page.get_by_role("textbox", name="Address1 *")

    @property
    def pin_code_input(self):
        return self.page.get_by_role("textbox", name="Pin code *")

    @property
    def join_button(self):
        return self.page.get_by_role("button", name="Join")

    def open_admin_add_form(self) -> None:
        settings_link = self.page.get_by_role(
            "link",
            name=re.compile(r"Setting", re.IGNORECASE),
        ).first
        expect(settings_link).to_be_visible(timeout=15000)
        settings_link.click()

        centre_list_link = self.page.get_by_role(
            "link",
            name=re.compile(r"Organisation Centre$", re.IGNORECASE),
        )
        expect(centre_list_link).to_be_visible(timeout=15000)
        centre_list_link.click()
        expect(self.page).to_have_url(
            re.compile(r"/organisationcentremaster/list", re.IGNORECASE),
            timeout=20000,
        )

        add_centre_button = self.page.get_by_role(
            "button",
            name=re.compile(r"Add Centre", re.IGNORECASE),
        )
        expect(add_centre_button).to_be_visible(timeout=15000)
        add_centre_button.click()
        expect(self.device_serial_input).to_be_visible(timeout=15000)

    def expect_admin_form_fields_visible(self) -> None:
        for field in (
            self.device_serial_input,
            self.centre_name_input,
            self.first_name_input,
            self.last_name_input,
            self.email_input,
            self.mobile_input,
            self.address_input,
            self.pin_code_input,
            self.page.get_by_role("button", name="Save & Close"),
        ):
            expect(field).to_be_visible(timeout=10000)

    def open_public_registration(self) -> None:
        self.page.goto(BASE_URL)
        self.page.get_by_role(
            "link",
            name=re.compile(r"Free Register", re.IGNORECASE),
        ).click()
        self.page.get_by_role(
            "tab",
            name="Device/Centre Registration",
        ).click()
        expect(self.device_serial_input).to_be_visible(timeout=15000)
        expect(self.join_button).to_be_visible()

    def join_with_device_code(self, device_code: str) -> None:
        self.device_serial_input.fill(device_code)
        self.join_button.click()
        wait_for_page_load(self.page)

    def expect_public_registration_form_visible(self) -> None:
        for field in (
            self.centre_name_input,
            self.first_name_input,
            self.last_name_input,
            self.email_input,
            self.mobile_input,
            self.address_input,
            self.pin_code_input,
            self.page.get_by_label("Title"),
            self.page.get_by_label("Gender"),
            self.page.get_by_label("Country"),
            self.page.get_by_label("Region"),
            self.page.get_by_label("City"),
            self.page.get_by_role("textbox", name="Password *", exact=True),
            self.page.get_by_role("textbox", name="Confirm Password *"),
        ):
            expect(field).to_be_visible(timeout=10000)

    def fill_location(self, country: str, region: str, city: str) -> None:
        country_select = self.page.get_by_label("Country", exact=True)
        region_select = self.page.get_by_label("Region", exact=True)
        city_select = self.page.get_by_label("City", exact=True)

        def select_option(select: Locator, requested_label: str) -> None:
            labels = [
                label.strip()
                for label in select.locator("option").all_inner_texts()
            ]
            match = next(
                (
                    label for label in labels
                    if label.casefold() == requested_label.casefold()
                ),
                None,
            )
            if match is None:
                prefix = f"{requested_label} (".casefold()
                match = next(
                    (
                        label for label in labels
                        if label.casefold().startswith(prefix)
                    ),
                    None,
                )
            if match is None:
                raise AssertionError(
                    f"Option {requested_label!r} was not found. "
                    f"Available options: {labels}"
                )
            selected = select.locator("option:checked")
            if selected.count() and selected.inner_text().strip() == match:
                return
            select.select_option(label=match)

        select_option(country_select, country)
        expect(
            region_select.locator("option").filter(has_text=region)
        ).to_have_count(1, timeout=15000)
        select_option(region_select, region)
        expect(
            city_select.locator("option").filter(has_text=city)
        ).to_have_count(1, timeout=15000)
        select_option(city_select, city)

    def complete_public_registration(
        self,
        *,
        device_code: str,
        country: str,
        region: str,
        city: str,
    ) -> tuple[str, str, str]:
        run_id = uuid4().hex[:12]
        centre_name = f"QA Centre {run_id}"
        email = f"qa.centre.{run_id}@example.com"
        password = f"Qa!{uuid4().hex}"

        self.join_with_device_code(device_code)
        expect(self.centre_name_input).to_be_visible(timeout=15000)
        self.centre_name_input.fill(centre_name)
        self.page.get_by_label("Title").select_option(label="Mrs")
        self.first_name_input.fill("QA")
        self.last_name_input.fill(f"Owner{run_id}")
        self.page.get_by_label("Gender").select_option(label="Female")
        self.email_input.fill(email)
        self.page.get_by_label("Calling Code").select_option(label="+91")
        self.mobile_input.fill(f"9{int(run_id, 16) % 1_000_000_000:09d}")
        self.address_input.fill("QA Centre Registration")
        self.page.get_by_role("textbox", name="Address2").fill("Test Address")
        self.fill_location(country, region, city)
        self.pin_code_input.fill("440015")
        self.page.get_by_role("textbox", name="Password *", exact=True).fill(password)
        self.page.get_by_role("textbox", name="Confirm Password *").fill(password)
        accept_terms_dialog(self.page)
        self.page.get_by_role(
            "button",
            name=re.compile(r"Register", re.IGNORECASE),
        ).click()
        wait_for_page_load(self.page)

        return centre_name, email, password

    def complete_admin_registration(
        self,
        *,
        device_code: str,
        country: str,
        region: str,
        city: str,
        centre_name: str | None = None,
        owner_email: str | None = None,
    ) -> str:
        run_id = uuid4().hex[:12]
        centre_name = centre_name or f"QA Admin Centre {run_id}"
        owner_email = owner_email or f"qa.admin.centre.{run_id}@example.com"
        self.device_serial_input.fill(device_code)
        self.centre_name_input.fill(centre_name)
        self.page.get_by_label("Title").select_option(label="Mrs")
        self.first_name_input.fill("QA")
        self.last_name_input.fill(f"Owner{run_id}")
        self.page.get_by_label("Gender").select_option(label="Female")
        self.email_input.fill(owner_email)
        self.page.get_by_label("Calling Code").select_option(label="+91")
        self.mobile_input.fill(f"9{int(run_id, 16) % 1_000_000_000:09d}")
        self.address_input.fill("QA Centre Registration")
        self.page.get_by_role("textbox", name="Address2").fill("Test Address")
        self.fill_location(country, region, city)
        self.pin_code_input.fill("440015")
        accept_terms_dialog(self.page)
        self.page.get_by_role("button", name="Save & Close").click()
        wait_for_page_load(self.page)
        return centre_name
