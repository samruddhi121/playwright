from __future__ import annotations

from datetime import datetime
import os
from uuid import uuid4

from playwright.sync_api import Locator, Page, TimeoutError as PlaywrightTimeoutError, expect


def wait_for_page_load(page: Page) -> None:
    """Wait for network to be idle."""
    page.wait_for_load_state("networkidle")


def accept_terms_dialog(page: Page) -> None:
    """Check the terms checkbox and accept its confirmation modal if shown."""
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
            if agree_button.count() == 0:
                agree_button = page.get_by_text("I Agree", exact=True)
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


def select_native_option_case_insensitive(
    select: Locator,
    requested_label: str,
) -> None:
    """Select an option from a native <select> matching exact or prefixed label."""
    labels = [
        label.strip()
        for label in select.locator("option").all_inner_texts()
    ]
    match = next(
        (label for label in labels if label.casefold() == requested_label.casefold()),
        None,
    )
    if match is None:
        prefix = f"{requested_label} (".casefold()
        match = next(
            (label for label in labels if label.casefold().startswith(prefix)),
            None,
        )
    if match is None:
        raise AssertionError(
            f"Option {requested_label!r} was not found. Available options: {labels}"
        )

    selected = select.locator("option:checked")
    if selected.count() and selected.inner_text().strip() == match:
        return
    select.select_option(label=match)


def generate_unique_person(
    prefix: str,
    *,
    email_domain: str = "example.com",
) -> dict[str, str]:
    """Generate unique identity fields for QA test records."""
    token = uuid4().hex[:10]
    letters_only = "".join(
        chr(ord("A") + (int(ch, 16) % 26)) for ch in token[:6]
    )
    first_name = f"{prefix}{letters_only}"
    last_name = f"QA{token[6:].upper()}"
    return {
        "token": token,
        "first_name": first_name,
        "last_name": last_name,
        "display_name": f"{first_name} {last_name}",
        "email": f"qa.{prefix.lower()}.{token}@{email_domain}",
        "mobile": f"9{int(token, 16) % 1_000_000_000:09d}",
    }


def take_screenshot(page: Page, name: str) -> str:
    """Save a full-page screenshot to test-results/screenshots/ and return its path."""
    os.makedirs("test-results/screenshots", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = f"test-results/screenshots/{name}_{timestamp}.png"
    page.screenshot(path=path, full_page=True)
    return path
