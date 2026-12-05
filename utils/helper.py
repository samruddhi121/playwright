from playwright.sync_api import Page, expect
from datetime import datetime
import os


def wait_for_page_load(page: Page) -> None:
    """Wait for network to be idle."""
    page.wait_for_load_state("networkidle")


def select_dropdown_option(page: Page, combobox_label: str, option_name: str) -> None:
    """Select an option from a Select2 / treeitem dropdown."""
    combobox = page.get_by_role("combobox", name=combobox_label).first
    expect(combobox).to_be_visible(timeout=10000)
    combobox.click()
    option = page.get_by_role("treeitem", name=option_name, exact=True)
    expect(option).to_be_visible(timeout=10000)
    option.click()


def take_screenshot(page: Page, name: str) -> None:
    """Save a full-page screenshot to test-results/screenshots/."""
    os.makedirs("test-results/screenshots", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    page.screenshot(
        path=f"test-results/screenshots/{name}_{timestamp}.png",
        full_page=True,
    )