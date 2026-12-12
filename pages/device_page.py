import re
from uuid import uuid4

from playwright.sync_api import Page, expect

from utils.test_data import BASE_URL


class DevicePage:
    def __init__(self, page: Page) -> None:
        self.page = page

    def create_active_master_device(self) -> str:
        serial_code = f"QACENTRE{uuid4().hex[:10].upper()}"
        device_name = f"QA Centre Setup Device {serial_code}"
        self.page.goto(
            f"{BASE_URL}dbtmdevicemaster/list",
            wait_until="domcontentloaded",
        )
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

        active = self.page.get_by_role("checkbox", name="Active")
        if not active.is_checked():
            active.check()
        master_device = self.page.get_by_role("checkbox", name="Master Device")
        if not master_device.is_checked():
            master_device.check()

        self.page.get_by_role("button", name="Save & Close").click()
        expect(self.page).to_have_url(
            re.compile(r"/dbtmdevicemaster/list", re.IGNORECASE),
            timeout=20000,
        )
        search = self.page.locator("#DataTables_SearchById")
        expect(search).to_be_visible(timeout=15000)
        search.fill(serial_code)
        self.page.locator("#DataTables_SearchButton").click()
        expect(
            self.page.get_by_role("row").filter(has_text=serial_code)
        ).to_be_visible(timeout=20000)
        return serial_code
