from uuid import uuid4

import pytest
from playwright.sync_api import Page

from pages.batch_page import BatchPage
from utils.test_data import BATCH_ACTIVITIES


def _new_batch_name(prefix: str) -> str:
    return f"{prefix}{uuid4().hex[:10].upper()}"


def _create_batch(batch_page: BatchPage, batch_name: str) -> None:
    """Complete the shared batch creation flow."""
    batch_page.open_activity_plan()
    batch_page.open_batches()
    batch_page.click_add_batch()
    batch_page.enter_batch_name(batch_name)
    batch_page.fill_location("Main Stadium")
    batch_page.select_frequency("Daily")
    batch_page.enter_dates()
    batch_page.enter_start_time("05:00")
    batch_page.select_duration(hours="01", minutes="00")
    batch_page.enable_active()
    batch_page.select_activities(BATCH_ACTIVITIES)
    batch_page.save_batch()


@pytest.mark.batch
@pytest.mark.qa_mutation
@pytest.mark.admin_required
def test_add_batch(logged_in_page: Page, batch_page: BatchPage) -> None:
    """Create a batch and verify it appears in the batches list."""
    batch_name = _new_batch_name("AddBatch")
    _create_batch(batch_page, batch_name)

    batch_page.search_batch(batch_name)
    batch_page.expect_batch_exists(batch_name)


@pytest.mark.batch
@pytest.mark.qa_mutation
@pytest.mark.admin_required
def test_update_batch(logged_in_page: Page, batch_page: BatchPage) -> None:
    """Create a batch, update its details, and verify the updated name."""
    batch_name = _new_batch_name("UpdateBatch")
    updated_batch_name = f"{batch_name}Updated"
    _create_batch(batch_page, batch_name)

    batch_page.search_batch(batch_name)
    batch_page.open_batch_for_edit(batch_name)
    batch_page.enter_batch_name(updated_batch_name)
    batch_page.fill_location("Main Stadium Updated")
    batch_page.enter_start_time("06:00")
    batch_page.select_duration(hours="03", minutes="00")
    batch_page.save_batch_changes()

    batch_page.return_to_batch_list()
    batch_page.search_batch(updated_batch_name)
    batch_page.expect_batch_exists(updated_batch_name)
