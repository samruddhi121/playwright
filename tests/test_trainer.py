import re

import pytest
from playwright.sync_api import Page, expect

from pages.trainer_page import TrainerPage
from utils.helper import generate_unique_person


@pytest.mark.trainer
@pytest.mark.admin_required
def test_trainer_list_page_loads(
    logged_in_page: Page,
    trainer_page: TrainerPage,
) -> None:
    trainer_page.open_list()

    expect(logged_in_page.locator("table")).to_be_visible()
    expect(trainer_page.add_trainer_link).to_be_visible()


@pytest.mark.trainer
@pytest.mark.qa_mutation
@pytest.mark.admin_required
def test_add_trainer_form_shows_required_fields(
    logged_in_page: Page,
    trainer_page: TrainerPage,
) -> None:
    trainer_page.open_list()
    trainer_page.open_add_form(create_joining_code=True)
    trainer_page.expect_add_form_fields_visible()
    expect(
        logged_in_page.get_by_role("checkbox", name="I agree to the terms and")
    ).to_be_visible()


@pytest.mark.trainer
@pytest.mark.qa_mutation
@pytest.mark.admin_required
def test_add_trainer_creates_record(
    logged_in_page: Page,
    trainer_page: TrainerPage,
) -> None:
    person = generate_unique_person("QATrainer")

    trainer_page.open_list()
    trainer_page.add_trainer(
        first_name=person["first_name"],
        last_name=person["last_name"],
        email=person["email"],
        mobile=person["mobile"],
    )

    expect(logged_in_page).to_have_url(
        re.compile(r"generaltrainermaster/list", re.IGNORECASE),
        timeout=20000,
    )
    trainer_page.expect_trainer_exists(person["first_name"])
