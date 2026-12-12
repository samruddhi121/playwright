from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect
from datetime import datetime
import os


def wait_for_page_load(page: Page) -> None:
    """Wait for network to be idle."""
    page.wait_for_load_state("networkidle")


def accept_terms_dialog(page: Page) -> None:
    terms = page.locator("#IsTermsAndCondition")
    expect(terms).to_be_visible(timeout=10000)
    expect(terms).to_be_enabled(timeout=10000)
    terms.scroll_into_view_if_needed()

    if not terms.is_checked():
        terms.click(force=True)
        modal = page.locator("#AddTermsAndConditionsContentId")
        try:
            modal.wait_for(state="visible", timeout=3000)
        except PlaywrightTimeoutError:
            if not terms.is_checked():
                raise AssertionError(
                    "The terms checkbox did not become checked and its dialog "
                    "did not open."
                ) from None
        else:
            agree_button = page.locator("#AcceptedTermsAndConditions")
            expect(agree_button).to_be_visible(timeout=10000)
            agree_button.click()

    expect(terms).to_be_checked(timeout=10000)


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