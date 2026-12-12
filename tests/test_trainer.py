import re
import random
import string
from uuid import uuid4

import pytest
from playwright.sync_api import Page, expect

from pages.trainer_page import TrainerPage


@pytest.mark.trainer
def test_trainer_list_page_loads(
    logged_in_page: Page,
    trainer_page: TrainerPage,
) -> None:
    trainer_page.open_list()

    expect(logged_in_page.locator("table")).to_be_visible()
    expect(trainer_page.add_trainer_link).to_be_visible()


@pytest.mark.trainer
def test_add_trainer_form_shows_required_fields(
    logged_in_page: Page,
    trainer_page: TrainerPage,
) -> None:
    trainer_page.open_list()
    trainer_page.open_add_form()
    trainer_page.expect_add_form_fields_visible()
    expect(logged_in_page.get_by_role("checkbox", name="I agree to the terms and")).to_be_visible()


@pytest.mark.trainer
@pytest.mark.qa_mutation
def test_add_trainer_creates_record(
    logged_in_page: Page,
    trainer_page: TrainerPage,
) -> None:
    run_id = uuid4().hex[:10]
    mobile = f"9{int(run_id, 16) % 1_000_000_000:09d}"
    email = f"qa.trainer.{run_id}@example.com"
    first_name = f"QA{''.join(random.choices(string.ascii_uppercase, k=8))}"

    trainer_page.open_list()
    trainer_page.add_trainer(
        first_name=first_name,
        last_name=f"Trainer{run_id}",
        email=email,
        mobile=mobile,
    )

    expect(logged_in_page).to_have_url(
        re.compile(r"generaltrainermaster/list", re.IGNORECASE),
        timeout=20000,
    )
    trainer_page.expect_trainer_exists(first_name)
