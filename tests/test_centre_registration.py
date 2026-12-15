import os
import re
from uuid import uuid4

import pytest
from playwright.sync_api import Page, expect

from pages.centre_registration_page import CentreRegistrationPage
from pages.login_page import LoginPage
from utils.test_data import BASE_URL


COUNTRY = os.getenv("PLAYWRIGHT_CENTRE_COUNTRY", "India")
REGION = os.getenv("PLAYWRIGHT_CENTRE_REGION", "Maharashtra")
CITY = os.getenv("PLAYWRIGHT_CENTRE_CITY", "Nagpur")


@pytest.mark.centre
@pytest.mark.centre_admin
def test_admin_add_centre_form_shows_required_fields(
    centre_admin_page: Page,
    centre_registration_page: CentreRegistrationPage,
) -> None:
    centre_registration_page.open_admin_add_form()
    centre_registration_page.expect_admin_form_fields_visible()
    expect(
        centre_admin_page.get_by_role(
            "checkbox",
            name=re.compile(r"I agree to the terms and", re.IGNORECASE),
        )
    ).to_be_visible()


@pytest.mark.centre
@pytest.mark.centre_admin
@pytest.mark.qa_mutation
def test_admin_add_centre_empty_submission_stays_on_form(
    centre_admin_page: Page,
    centre_registration_page: CentreRegistrationPage,
) -> None:
    centre_registration_page.open_admin_add_form()
    centre_admin_page.get_by_role("button", name="Save & Close").click()
    expect(centre_registration_page.device_serial_input).to_be_visible()
    expect(centre_registration_page.centre_name_input).to_be_visible()


@pytest.mark.centre
@pytest.mark.public_smoke
def test_public_free_registration_opens_device_centre_tab(
    page: Page,
    centre_registration_page: CentreRegistrationPage,
) -> None:
    centre_registration_page.open_public_registration()
    expect(centre_registration_page.device_serial_input).to_be_visible()
    expect(centre_registration_page.join_button).to_be_enabled()


@pytest.mark.centre
@pytest.mark.public_smoke
def test_public_free_registration_rejects_unknown_device_code(
    page: Page,
    centre_registration_page: CentreRegistrationPage,
) -> None:
    centre_registration_page.open_public_registration()
    centre_registration_page.join_with_device_code(
        f"INVALID-{uuid4().hex[:12]}"
    )
    expect(centre_registration_page.device_serial_input).to_be_visible()
    expect(centre_registration_page.centre_name_input).to_be_hidden()


@pytest.mark.centre
@pytest.mark.centre_admin
@pytest.mark.qa_mutation
def test_public_free_registration_valid_device_code_opens_form(
    page: Page,
    centre_registration_page: CentreRegistrationPage,
    active_centre_device_serial: str,
) -> None:
    page.goto(f"{BASE_URL}User/Logout", wait_until="domcontentloaded")
    centre_registration_page.open_public_registration()
    centre_registration_page.join_with_device_code(active_centre_device_serial)
    centre_registration_page.expect_public_registration_form_visible()


@pytest.mark.centre
@pytest.mark.centre_admin
@pytest.mark.qa_mutation
def test_admin_can_create_centre(
    centre_admin_page: Page,
    centre_registration_page: CentreRegistrationPage,
    active_centre_device_serial: str,
) -> None:
    centre_registration_page.open_admin_add_form()
    centre_name = centre_registration_page.complete_admin_registration(
        device_code=active_centre_device_serial,
        country=COUNTRY,
        region=REGION,
        city=CITY,
    )
    expect(centre_admin_page.get_by_text(centre_name, exact=True)).to_be_visible(
        timeout=20000
    )


@pytest.mark.centre
@pytest.mark.centre_admin
@pytest.mark.qa_mutation
def test_public_user_can_register_centre_and_log_in(
    page: Page,
    centre_registration_page: CentreRegistrationPage,
    active_centre_device_serial: str,
) -> None:
    page.goto(f"{BASE_URL}User/Logout", wait_until="domcontentloaded")
    centre_registration_page.open_public_registration()
    _, email, password = centre_registration_page.complete_public_registration(
        device_code=active_centre_device_serial,
        country=COUNTRY,
        region=REGION,
        city=CITY,
    )

    login_page = LoginPage(page)
    login_page.expect_login_page_visible()
    login_page.login(email, password, remember_me=False)
    expect(page).to_have_url(re.compile(r"dbtmdashboard", re.IGNORECASE))
