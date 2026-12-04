import os
import sys
import random
import string
import pytest

# Ensure project root is in sys.path when running script directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from playwright.sync_api import expect
from pages.batch_page import BatchPage
from utils.test_data import BATCH_ACTIVITIES


def _new_batch_name(prefix: str) -> str:
    run_id = "".join(random.choices(string.ascii_letters, k=6))
    return f"{prefix}{run_id}"


def _create_batch(batch_page: BatchPage, batch_name: str) -> None:
    batch_page.login()
    batch_page.open_activity_plan()
    batch_page.open_batches()
    batch_page.click_add_batch()
    batch_page.enter_batch_name(batch_name)
    batch_page.fill_location("Main Stadium")
    batch_page.select_frequency("Daily")
    batch_page.enter_dates(start_day="24", end_day="30")
    batch_page.enter_start_time("05:00")
    batch_page.select_duration(hours="01", minutes="00")
    batch_page.enable_active()
    batch_page.select_activities(BATCH_ACTIVITIES)
    batch_page.save_batch()


@pytest.mark.batch
def test_add_batch(batch_page: BatchPage) -> None:
    """Create a batch and verify it appears in the batches list."""
    batch_name = _new_batch_name("AddBatch")
    _create_batch(batch_page, batch_name)

    batch_page.search_batch(batch_name)
    batch_page.expect_batch_exists(batch_name)


@pytest.mark.batch
def test_update_batch(batch_page: BatchPage) -> None:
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


if __name__ == "__main__":
    # pyrefly: ignore [missing-import]
    import pytest
    sys.exit(pytest.main(["-s", __file__]))
