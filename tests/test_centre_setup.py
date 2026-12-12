import os
import re
from datetime import date, timedelta
from uuid import uuid4

import pytest
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect

from pages.batch_page import BatchPage
from pages.centre_registration_page import CentreRegistrationPage
from pages.device_page import DevicePage
from pages.trainer_page import TrainerPage
from pages.trainee_page import TraineePage
from utils.helper import wait_for_page_load
from utils.test_data import (
    BASE_URL,
    BATCH_ACTIVITIES,
    QA_MUTATION_ALLOWED_BASE_URLS,
)


INITIAL_PASSWORD = os.getenv("PLAYWRIGHT_SETUP_INITIAL_PASSWORD", "")
TRAINER_INITIAL_PASSWORD = os.getenv(
    "PLAYWRIGHT_SETUP_TRAINER_INITIAL_PASSWORD",
    INITIAL_PASSWORD,
)
NEW_PASSWORD = os.getenv("PLAYWRIGHT_SETUP_NEW_PASSWORD", "")
REUSE_DEVICE_CODE = os.getenv("PLAYWRIGHT_CENTRE_SETUP_DEVICE_CODE", "").strip()
RESUME_CENTRE_NAME = os.getenv(
    "PLAYWRIGHT_CENTRE_SETUP_RESUME_CENTRE",
    "",
).strip()
RESUME_OWNER_EMAIL = os.getenv(
    "PLAYWRIGHT_CENTRE_SETUP_RESUME_OWNER_EMAIL",
    "",
).strip()
RESUME_TRAINER_NAME = os.getenv(
    "PLAYWRIGHT_CENTRE_SETUP_RESUME_TRAINER_NAME",
    "",
).strip()
RESUME_TRAINER_EMAIL = os.getenv(
    "PLAYWRIGHT_CENTRE_SETUP_RESUME_TRAINER_EMAIL",
    "",
).strip()
RESUME_TRAINEE_CODES = (
    os.getenv("PLAYWRIGHT_CENTRE_SETUP_RESUME_TRAINEE_CODES", "").strip() == "1"
)
RESUME_BATCH_NAME = os.getenv(
    "PLAYWRIGHT_CENTRE_SETUP_RESUME_BATCH_NAME",
    "",
).strip()
RESUME_CAMP_NAME = os.getenv(
    "PLAYWRIGHT_CENTRE_SETUP_RESUME_CAMP_NAME",
    "",
).strip()
RESUME_CAMP_TRAINEE_COUNT = int(
    os.getenv("PLAYWRIGHT_CENTRE_SETUP_RESUME_CAMP_TRAINEE_COUNT", "0")
)
RESUME_TRAINER_TRAINEE_COUNT = int(
    os.getenv("PLAYWRIGHT_CENTRE_SETUP_RESUME_TRAINER_TRAINEE_COUNT", "0")
)
RESUME_OWNER_BATCH_TRAINEE_COUNT = int(
    os.getenv("PLAYWRIGHT_CENTRE_SETUP_RESUME_OWNER_BATCH_TRAINEE_COUNT", "0")
)
ADD_BATCH_TRAINEES_AS_OWNER = (
    os.getenv("PLAYWRIGHT_CENTRE_SETUP_ADD_BATCH_TRAINEES_AS_OWNER", "").strip()
    == "1"
)
COUNTRY = os.getenv("PLAYWRIGHT_CENTRE_COUNTRY", "India")
REGION = os.getenv("PLAYWRIGHT_CENTRE_REGION", "Maharashtra")
CITY = os.getenv("PLAYWRIGHT_CENTRE_CITY", "Nagpur")
def _login_with_password_setup(
    page: Page,
    email: str,
    initial_password: str,
    new_password: str,
) -> None:
    page.goto(BASE_URL, wait_until="domcontentloaded")
    email_input = page.get_by_role("textbox", name="Email Address/Username *")
    password_input = page.get_by_role("textbox", name="Password *")
    email_input.fill(email)
    password_input.fill(initial_password)
    page.get_by_role("button", name=re.compile(r"Log In", re.IGNORECASE)).click(
        no_wait_after=True
    )

    current_password = page.get_by_role(
        "textbox",
        name="Current Password *",
    )
    try:
        current_password.wait_for(state="visible", timeout=7000)
    except PlaywrightTimeoutError:
        expect(page.locator('a[href="/dbtmdashboard/index"]').first).to_be_visible(
            timeout=30000
        )
        return

    current_password.fill(initial_password)
    page.get_by_role(
        "textbox",
        name=re.compile(r"Password must be at least 8", re.IGNORECASE),
    ).fill(new_password)
    page.get_by_role("textbox", name="Confirm Password *").fill(new_password)
    page.get_by_role(
        "button",
        name=re.compile(r"Change Password", re.IGNORECASE),
    ).click(no_wait_after=True)
    expect(email_input).to_be_visible(timeout=20000)

    email_input.fill(email)
    password_input.fill(new_password)
    page.get_by_role("button", name=re.compile(r"Log In", re.IGNORECASE)).click(
        no_wait_after=True
    )
    expect(page.locator('a[href="/dbtmdashboard/index"]').first).to_be_visible(
        timeout=30000
    )


def _login_superadmin(page: Page) -> None:
    email = os.getenv("PLAYWRIGHT_CENTRE_ADMIN_EMAIL", "").strip()
    password = os.getenv("PLAYWRIGHT_CENTRE_ADMIN_PASSWORD", "")
    if not email or not password:
        pytest.fail(
            "Set PLAYWRIGHT_CENTRE_ADMIN_EMAIL and "
            "PLAYWRIGHT_CENTRE_ADMIN_PASSWORD locally."
        )
    page.goto(BASE_URL, wait_until="domcontentloaded")
    page.get_by_role("textbox", name="Email Address/Username *").fill(email)
    page.get_by_role("textbox", name="Password *").fill(password)
    page.get_by_role("button", name=re.compile(r"Log In", re.IGNORECASE)).click(
        no_wait_after=True
    )
    expect(page.locator('a[href="/dbtmdashboard/index"]').first).to_be_visible(
        timeout=30000
    )


def _logout(page: Page) -> None:
    page.goto(f"{BASE_URL}User/Logout", wait_until="domcontentloaded")
    expect(
        page.get_by_role("textbox", name="Email Address/Username *")
    ).to_be_visible(timeout=20000)


def _configure_new_centre(
    page: Page,
    centre_name: str,
) -> None:
    page.goto(
        f"{BASE_URL}organisationcentremaster/list",
        wait_until="domcontentloaded",
    )
    search = page.locator("#DataTables_SearchById")
    expect(search).to_be_visible(timeout=15000)
    expect(search).to_be_enabled(timeout=30000)
    search.fill(centre_name)
    page.locator("#DataTables_SearchButton").click()
    centre_row = page.get_by_role("row").filter(has_text=centre_name)
    expect(centre_row).to_be_visible(timeout=20000)
    centre_row.get_by_role("link").first.click()
    page.get_by_role(
        "link",
        name=re.compile(r"DBTM Centre Wise Setting", re.IGNORECASE),
    ).click()

    centre_type = page.get_by_role(
        "combobox",
        name="---------Select----------",
    )
    centre_type.click()
    page.get_by_role("treeitem", name="School", exact=True).click()
    page.get_by_role("textbox", name="Allow Batch User *").fill("10")
    page.get_by_role("textbox", name="Allow Camp User *").fill("10")
    page.get_by_role("button", name="Save").click()
    wait_for_page_load(page)

    page.get_by_role("button", name="Centrewise Activity List").click()
    page.get_by_label("Show 102550100 entries").select_option("100")
    select_all = page.locator("#chkSelectAll")
    expect(select_all).to_be_visible(timeout=15000)
    if not select_all.is_checked():
        select_all.check()
    page.get_by_role("button", name="Associate").first.click()
    page.get_by_role("button", name="Yes", exact=True).click()
    wait_for_page_load(page)


def _create_trainee_joining_codes(
    page: Page,
    trainer_name: str,
    quantity: int,
) -> None:
    page.goto(
        f"{BASE_URL}dbtmorganisationcentrewisejoiningcode/traineelist",
        wait_until="domcontentloaded",
    )
    create_link = page.get_by_role(
        "link",
        name=re.compile(r"Create Trainee Joining Code", re.IGNORECASE),
    )
    expect(create_link).to_be_visible(timeout=15000)
    create_link.click()

    trainer_select = page.locator("#Custom1")
    expect(trainer_select).to_be_attached(timeout=15000)
    options = trainer_select.locator("option")
    target_name = re.sub(r"[^a-z0-9]", "", trainer_name.casefold())
    try:
        page.wait_for_function(
            """({target}) => Array.from(
                document.querySelectorAll("#Custom1 option")
            ).some(option =>
                option.textContent
                    .toLowerCase()
                    .replace(/[^a-z0-9]/g, "") === target
            )""",
            arg={"target": target_name},
            timeout=15000,
        )
    except PlaywrightTimeoutError:
        available = options.all_inner_texts()
        raise AssertionError(
            f"Trainer {trainer_name!r} is not available for a trainee code. "
            f"Available trainers: {available}"
        ) from None

    option_label = next(
        (
            label.strip()
            for label in options.all_inner_texts()
            if re.sub(r"[^a-z0-9]", "", label.casefold()) == target_name
        ),
        None,
    )
    if option_label is None:
        available = options.all_inner_texts()
        raise AssertionError(
            f"Trainer {trainer_name!r} is not available for a trainee code. "
            f"Available trainers: {available}"
        )
    trainer_select.select_option(label=option_label)
    page.get_by_role(
        "textbox",
        name="Joining Code Quantity *",
    ).fill(str(quantity))

    reserved = page.locator("#IsReserved")
    if reserved.count() and reserved.is_checked():
        reserved.uncheck()
    page.get_by_role("button", name="Save & Close").click()
    expect(page).to_have_url(
        re.compile(
            r"/dbtmorganisationcentrewisejoiningcode/traineelist",
            re.IGNORECASE,
        ),
        timeout=20000,
    )


def _new_trainee_data(prefix: str) -> dict[str, str]:
    token = uuid4().hex[:10]
    return {
        "first_name": f"{prefix}{token[:6]}",
        "last_name": token[6:],
        "display_name": f"QA {prefix} {token}",
        "email": f"qa.{prefix.lower()}.{token}@example.com",
        "mobile": f"9{int(token, 16) % 1_000_000_000:09d}",
    }


def _add_trainee(
    trainee_page: TraineePage,
    *,
    prefix: str,
    user_type: str,
) -> None:
    data = _new_trainee_data(prefix)
    trainee_page.click_add_trainee()
    trainee_page.complete_type_1_trainee(
        title="Miss",
        first_name=data["first_name"],
        last_name=data["last_name"],
        display_name=data["display_name"],
        gender="Female",
        weight="67",
        height="145",
        specialization="Cricket-Right Hand Batsman & Wicketkeeper",
        email=data["email"],
        mobile=data["mobile"],
        user_type=user_type,
    )


def _select_camp_date(page: Page, field_name: str, target: date) -> None:
    field = page.get_by_role("textbox", name=field_name)
    expect(field).to_have_class(re.compile(r"\bhasDatepicker\b"))
    field.click()
    calendar = page.locator("#ui-datepicker-div")
    try:
        calendar.wait_for(state="visible", timeout=3000)
    except PlaywrightTimeoutError:
        field.evaluate(
            """(element, value) => {
                if (!window.jQuery || !window.jQuery.fn.datepicker) {
                    throw new Error("The camp date picker is not initialized.");
                }
                window.jQuery(element).datepicker("setDate", value);
                window.jQuery(element).trigger("change");
            }""",
            target.strftime("%Y-%m-%d"),
        )
        expect(field).to_have_value(target.strftime("%Y-%m-%d"))
        return

    calendar.locator("select.ui-datepicker-month").select_option(
        str(target.month - 1)
    )
    calendar.locator("select.ui-datepicker-year").select_option(str(target.year))
    day = calendar.locator(
        "td[data-handler='selectDay']"
        f"[data-month='{target.month - 1}'][data-year='{target.year}'] "
        f"a[data-date='{target.day}']"
    )
    day.click()
    expect(field).to_have_value(target.strftime("%Y-%m-%d"))
    expect(calendar).to_be_hidden(timeout=5000)


def _create_camp(page: Page, camp_name: str) -> None:
    page.get_by_role("link", name=re.compile(r"Activity Plan", re.IGNORECASE)).click()
    page.get_by_role("link", name=re.compile(r"Camp", re.IGNORECASE)).click()
    page.get_by_role("button", name=re.compile(r"Add Camp", re.IGNORECASE)).click()
    expect(page).to_have_url(
        re.compile(r"/dbtmcampmaster/create(?:\?|$)", re.IGNORECASE),
        timeout=20000,
    )
    page.wait_for_load_state("networkidle")

    page.get_by_role("textbox", name="Camp Name *").fill(camp_name)
    page.get_by_role("textbox", name="Camp Location").fill("QA Test Ground")
    search_inputs = page.locator('input[type="search"]:visible')
    if search_inputs.count() > 2:
        search_inputs.nth(2).press("Tab")

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=6)
    _select_camp_date(page, "Camp Start Date *", start_date)
    _select_camp_date(page, "Camp End Date *", end_date)

    page.get_by_role("textbox", name="Camp Time *").fill("05:00")
    page.locator("#DurationHours").select_option("01")
    page.locator("#DurationMinutes").select_option("00")
    active = page.get_by_role("checkbox", name="Active")
    if not active.is_checked():
        active.check()

    activity_select = page.locator("#ActivityDropdownDiv select").first
    if activity_select.count():
        activity_select.select_option(label=BATCH_ACTIVITIES[0])
    else:
        activity_dropdown = page.locator("#ActivityDropdownDiv").get_by_role(
            "combobox"
        ).first
        activity_dropdown.click()
        page.get_by_role(
            "option",
            name=BATCH_ACTIVITIES[0],
            exact=True,
        ).click()

    page.get_by_role("button", name="Save & Close").click()
    expect(page.get_by_text(camp_name, exact=True)).to_be_visible(timeout=20000)


def _create_batch(page: Page, batch_name: str) -> None:
    batch_page = BatchPage(page)
    batch_page.open_activity_plan()
    batch_page.open_batches()
    batch_page.click_add_batch()
    batch_page.enter_batch_name(batch_name)
    batch_page.fill_location("QA Test Ground")
    batch_page.select_frequency("Daily")
    batch_page.enter_dates(start_day="24", end_day="30")
    batch_page.enter_start_time("05:00")
    batch_page.select_duration(hours="01", minutes="00")
    batch_page.enable_active()
    batch_page.select_activities(BATCH_ACTIVITIES)
    batch_page.save_batch()
    batch_page.search_batch(batch_name)
    batch_page.expect_batch_exists(batch_name)


def _expect_camp_exists(page: Page, camp_name: str) -> None:
    page.goto(f"{BASE_URL}dbtmcampmaster/list", wait_until="domcontentloaded")
    search_box = page.locator("#DataTables_SearchById")
    expect(search_box).to_be_visible(timeout=15000)
    search_box.fill(camp_name)
    page.locator("#DataTables_SearchButton").click()
    wait_for_page_load(page)
    expect(page.get_by_text(camp_name, exact=True)).to_be_visible(timeout=15000)


@pytest.mark.centre
@pytest.mark.trainer
@pytest.mark.trainee
@pytest.mark.batch
@pytest.mark.activity
@pytest.mark.qa_mutation
def test_create_centre_training_setup(
    page: Page,
    centre_registration_page: CentreRegistrationPage,
) -> None:
    if not INITIAL_PASSWORD or not NEW_PASSWORD:
        pytest.fail(
            "Set PLAYWRIGHT_SETUP_INITIAL_PASSWORD and "
            "PLAYWRIGHT_SETUP_NEW_PASSWORD locally."
        )
    if BASE_URL not in QA_MUTATION_ALLOWED_BASE_URLS:
        pytest.fail(
            "The setup script only allows the QA or Preprod admin URL. "
            f"Configured URL: {BASE_URL}"
        )

    if bool(RESUME_CENTRE_NAME) != bool(RESUME_OWNER_EMAIL):
        pytest.fail(
            "Set both PLAYWRIGHT_CENTRE_SETUP_RESUME_CENTRE and "
            "PLAYWRIGHT_CENTRE_SETUP_RESUME_OWNER_EMAIL to resume an existing centre."
        )
    if bool(RESUME_TRAINER_NAME) != bool(RESUME_TRAINER_EMAIL):
        pytest.fail(
            "Set both PLAYWRIGHT_CENTRE_SETUP_RESUME_TRAINER_NAME and "
            "PLAYWRIGHT_CENTRE_SETUP_RESUME_TRAINER_EMAIL to reuse a trainer."
        )
    if not 0 <= RESUME_CAMP_TRAINEE_COUNT <= 3:
        pytest.fail(
            "PLAYWRIGHT_CENTRE_SETUP_RESUME_CAMP_TRAINEE_COUNT must be between 0 and 3."
        )
    if not 0 <= RESUME_TRAINER_TRAINEE_COUNT <= 2:
        pytest.fail(
            "PLAYWRIGHT_CENTRE_SETUP_RESUME_TRAINER_TRAINEE_COUNT must be between 0 and 2."
        )
    if not 0 <= RESUME_OWNER_BATCH_TRAINEE_COUNT <= 2:
        pytest.fail(
            "PLAYWRIGHT_CENTRE_SETUP_RESUME_OWNER_BATCH_TRAINEE_COUNT "
            "must be between 0 and 2."
        )

    _login_superadmin(page)
    run_id = uuid4().hex[:10]
    if RESUME_CENTRE_NAME:
        centre_name = RESUME_CENTRE_NAME
        owner_email = RESUME_OWNER_EMAIL
        device_serial = REUSE_DEVICE_CODE or "(created in an earlier run)"
        print(f"Resuming existing centre: {centre_name}")
    else:
        centre_name = f"QA Setup Centre {run_id}"
        owner_email = f"qa.owner.{run_id}@example.com"

    if RESUME_TRAINER_NAME:
        trainer_name = RESUME_TRAINER_NAME
        trainer_email = RESUME_TRAINER_EMAIL
    else:
        trainer_first_name = f"QATrainer{run_id[:5]}"
        trainer_last_name = f"Centre{run_id[5:]}"
        trainer_name = f"{trainer_first_name} {trainer_last_name}"
        trainer_email = f"qa.trainer.{run_id}@example.com"
        trainer_mobile = f"9{int(run_id, 16) % 1_000_000_000:09d}"

    if not RESUME_CENTRE_NAME:
        device_serial = REUSE_DEVICE_CODE or DevicePage(
            page
        ).create_active_master_device()
        print(f"Using centre device serial: {device_serial}")
        centre_registration_page.open_admin_add_form()
        centre_registration_page.complete_admin_registration(
            device_code=device_serial,
            country=COUNTRY,
            region=REGION,
            city=CITY,
            centre_name=centre_name,
            owner_email=owner_email,
        )
        expect(page).to_have_url(
            re.compile(r"/organisationcentremaster/list", re.IGNORECASE),
            timeout=20000,
        )
    if not RESUME_CENTRE_NAME:
        _configure_new_centre(page, centre_name)
    else:
        print("Resuming after centre settings and activity association.")

    _logout(page)
    _login_with_password_setup(
        page,
        owner_email,
        INITIAL_PASSWORD,
        NEW_PASSWORD,
    )

    if not RESUME_TRAINER_NAME:
        trainer_page = TrainerPage(page)
        trainer_page.add_trainer(
            first_name=trainer_first_name,
            last_name=trainer_last_name,
            email=trainer_email,
            mobile=trainer_mobile,
        )
        trainer_page.expect_trainer_exists(trainer_first_name)
    print(f"Using trainer: {trainer_name}; login: {trainer_email}")
    if RESUME_TRAINEE_CODES:
        print("Reusing existing trainee joining codes.")
    else:
        _create_trainee_joining_codes(page, trainer_name, quantity=10)

    run_id = uuid4().hex[:10]
    batch_name = RESUME_BATCH_NAME or f"QA Batch {run_id}"
    if RESUME_BATCH_NAME:
        batch_page = BatchPage(page)
        batch_page.open_activity_plan()
        batch_page.open_batches()
        batch_page.search_batch(batch_name)
        batch_page.expect_batch_exists(batch_name)
        print(f"Reusing existing batch: {batch_name}")
    else:
        _create_batch(page, batch_name)

    camp_name = RESUME_CAMP_NAME or f"QA Camp {run_id}"
    if RESUME_CAMP_NAME:
        _expect_camp_exists(page, camp_name)
        print(f"Reusing existing camp: {camp_name}")
    else:
        _create_camp(page, camp_name)

    trainee_page = TraineePage(page)
    for index in range(RESUME_CAMP_TRAINEE_COUNT, 3):
        _add_trainee(
            trainee_page,
            prefix=f"Camp{index}",
            user_type="Camp User",
        )

    if ADD_BATCH_TRAINEES_AS_OWNER:
        print("Adding remaining Batch Users while logged in as the centre owner.")
        for index in range(RESUME_OWNER_BATCH_TRAINEE_COUNT, 2):
            _add_trainee(
                trainee_page,
                prefix=f"OwnerBatch{index}",
                user_type="Batch User",
            )
    else:
        _logout(page)
        _login_with_password_setup(
            page,
            trainer_email,
            TRAINER_INITIAL_PASSWORD,
            NEW_PASSWORD,
        )
        for index in range(RESUME_TRAINER_TRAINEE_COUNT, 2):
            _add_trainee(
                trainee_page,
                prefix=f"Trainer{index}",
                user_type="Batch User",
            )

    print(
        "QA setup completed. Device serial: %s; centre: %s; owner: %s; trainer: %s"
        % (device_serial, centre_name, owner_email, trainer_email)
    )
