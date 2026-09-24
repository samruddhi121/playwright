import os
import sys
import random
import string

# Ensure project root is in sys.path when running script directly
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from playwright.sync_api import Page, expect
from pages.batch_page import BatchPage


def test_add_batch(page: Page, batch_page: BatchPage) -> None:
    """Test Case: Add Batch with dynamic batch name and stable activity selection."""

    # 1. Generate unique dynamic batch name for every execution
    run_id = "".join(random.choices(string.ascii_letters, k=6))
    batch_name = f"AddBatch{run_id}"

    print(f"\nGenerated Batch Name: {batch_name}")

    # 2. Login
    batch_page.login()

    # 3. Open Dashboard -> Navigate to Activity Plan -> Batches
    batch_page.open_activity_plan()
    batch_page.open_batches()

    # 4. Click Add Batch
    batch_page.click_add_batch()

    # 5. Fill Batch Name
    batch_page.enter_batch_name(batch_name)

    # Fill mandatory Custom1 location field required before Save
    batch_page.fill_location("Main Stadium")

    # 6. Select frequency: Daily
    batch_page.select_frequency("Daily")

    # 7 & 8. Enter Start Date and End Date
    batch_page.enter_dates(start_day="24", end_day="30")

    # 9. Enter Batch Start Time: 05:00
    batch_page.enter_start_time("05:00")

    # 10. Select Duration: Hours = 01, Minutes = 00
    batch_page.select_duration(hours="01", minutes="00")

    # 11. Enable Active
    batch_page.enable_active()

    # 12. Select required activities from Activity dropdown using stable locator
    batch_page.select_activities("2Gate 10 Meter Sprint (0-10)")

    # 13. Save batch using Save & Close
    batch_page.save_batch()

    # 14 & 15. Verify batch creation & newly created batch visible in Batches list
    batch_page.search_batch(batch_name)

    # 16. Assert batch existence using Playwright expect()
    batch_page.expect_batch_exists(batch_name)


if __name__ == "__main__":
    # pyrefly: ignore [missing-import]
    import pytest
    sys.exit(pytest.main(["-s", __file__]))
