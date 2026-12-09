import os
import re
from uuid import uuid4

import pytest
from playwright.sync_api import Page, expect

from pages.centre_registration_page import CentreRegistrationPage
from pages.login_page import LoginPage


ADMIN_DEVICE_CODE = os.getenv("PLAYWRIGHT_CENTRE_ADMIN_DEVICE_CODE", "").strip()
PUBLIC_DEVICE_CODE = os.getenv("PLAYWRIGHT_CENTRE_PUBLIC_DEVICE_CODE", "").strip()
RUN_CENTRE_MUTATION_TESTS = (
    os.getenv("PLAYWRIGHT_RUN_CENTRE_MUTATION_TESTS", "").strip() == "1"
)
COUNTRY = os.getenv("PLAYWRIGHT_CENTRE_COUNTRY", "India")
REGION = os.getenv("PLAYWRIGHT_CENTRE_REGION", "Maharashtra")
CITY = os.getenv("PLAYWRIGHT_CENTRE_CITY", "Nagpur")


@pytest.mark.centre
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
@pytest.mark.qa_mutation
@pytest.mark.skipif(
    not RUN_CENTRE_MUTATION_TESTS,
    reason="Set PLAYWRIGHT_RUN_CENTRE_MUTATION_TESTS=1 to submit QA forms.",
)
def test_admin_add_centre_empty_submission_stays_on_form(
    centre_admin_page: Page,
    centre_registration_page: CentreRegistrationPage,
) -> None:
    centre_registration_page.open_admin_add_form()
    centre_admin_page.get_by_role("button", name="Save & Close").click()
    expect(centre_registration_page.device_serial_input).to_be_visible()
    expect(centre_registration_page.centre_name_input).to_be_visible()


@pytest.mark.centre
def test_public_free_registration_opens_device_centre_tab(
    page: Page,
    centre_registration_page: CentreRegistrationPage,
) -> None:
    centre_registration_page.open_public_registration()
    expect(centre_registration_page.device_serial_input).to_be_visible()
    expect(centre_registration_page.join_button).to_be_enabled()


@pytest.mark.centre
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
@pytest.mark.qa_mutation
@pytest.mark.skipif(
    not RUN_CENTRE_MUTATION_TESTS or not PUBLIC_DEVICE_CODE,
    reason=(
        "Set PLAYWRIGHT_RUN_CENTRE_MUTATION_TESTS=1 and "
        "PLAYWRIGHT_CENTRE_PUBLIC_DEVICE_CODE to an unused QA device code."
    ),
)
def test_public_free_registration_valid_device_code_opens_form(
    page: Page,
    centre_registration_page: CentreRegistrationPage,
) -> None:
    centre_registration_page.open_public_registration()
    centre_registration_page.join_with_device_code(PUBLIC_DEVICE_CODE)
    centre_registration_page.expect_public_registration_form_visible()


@pytest.mark.centre
@pytest.mark.qa_mutation
@pytest.mark.skipif(
    not RUN_CENTRE_MUTATION_TESTS or not ADMIN_DEVICE_CODE,
    reason=(
        "Set PLAYWRIGHT_RUN_CENTRE_MUTATION_TESTS=1 and "
        "PLAYWRIGHT_CENTRE_ADMIN_DEVICE_CODE to create an admin centre in QA."
    ),
)
def test_admin_can_create_centre(
    centre_admin_page: Page,
    centre_registration_page: CentreRegistrationPage,
) -> None:
    centre_registration_page.open_admin_add_form()
    centre_name = centre_registration_page.complete_admin_registration(
        device_code=ADMIN_DEVICE_CODE,
        country=COUNTRY,
        region=REGION,
        city=CITY,
    )
    expect(centre_admin_page.get_by_text(centre_name, exact=True)).to_be_visible(
        timeout=20000
    )


@pytest.mark.centre
@pytest.mark.qa_mutation
@pytest.mark.skipif(
    not RUN_CENTRE_MUTATION_TESTS or not PUBLIC_DEVICE_CODE,
    reason=(
        "Set PLAYWRIGHT_RUN_CENTRE_MUTATION_TESTS=1 and "
        "PLAYWRIGHT_CENTRE_PUBLIC_DEVICE_CODE to create a public centre in QA."
    ),
)
def test_public_user_can_register_centre_and_log_in(
    page: Page,
    centre_registration_page: CentreRegistrationPage,
) -> None:
    centre_registration_page.open_public_registration()
    _, email, password = centre_registration_page.complete_public_registration(
        device_code=PUBLIC_DEVICE_CODE,
        country=COUNTRY,
        region=REGION,
        city=CITY,
    )

    login_page = LoginPage(page)
    login_page.expect_login_page_visible()
    login_page.login(email, password, remember_me=False)
    expect(page).to_have_url(re.compile(r"dbtmdashboard", re.IGNORECASE))
