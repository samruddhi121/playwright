from __future__ import annotations

import re
from uuid import uuid4

from playwright.sync_api import Page, expect

from pages.base_page import BasePage


class DevicePage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)

    def create_active_master_device(self) -> str:
        serial_code = f"QACENTRE{uuid4().hex[:10].upper()}"
        device_name = f"QA Centre Setup Device {serial_code}"
        self.goto_path("dbtmdevicemaster/list")
        self.page.get_by_role(
            "button",
            name=re.compile(r"Add Master Device", re.IGNORECASE),
        ).click()

        self.page.get_by_role("textbox", name="Device Name *").fill(device_name)
        self.page.get_by_role("textbox", name="Serial Code *").fill(serial_code)
        device_status = self.page.get_by_role(
            "combobox",
            name="---------Select----------",
        )
        device_status.click()
        self.page.get_by_role("treeitem", name="Active", exact=True).click()

        self.page.get_by_role("textbox", name="Registration Date *").click()
        self.page.get_by_role("button", name="Today", exact=True).click()
        self.page.get_by_role(
            "textbox",
            name="Warranty Expiration Period In Month *",
        ).fill("12")

        for checkbox_name in ("Active", "Master Device"):
            checkbox = self.page.get_by_role("checkbox", name=checkbox_name)
            if not checkbox.is_checked():
                checkbox.check()

        self.click_save_and_close()
        expect(self.page).to_have_url(
            re.compile(r"/dbtmdevicemaster/list", re.IGNORECASE),
            timeout=20000,
        )
        self.search_table(serial_code)
        expect(
            self.page.get_by_role("row").filter(has_text=serial_code)
        ).to_be_visible(timeout=20000)
        return serial_code
