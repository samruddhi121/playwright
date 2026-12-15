import os
import re
from uuid import uuid4

import pytest
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeoutError, expect

from pages.batch_page import BatchPage
from pages.camp_page import CampPage
from pages.centre_registration_page import CentreRegistrationPage
from pages.device_page import DevicePage
from pages.trainee_page import TraineePage
from pages.trainer_page import TrainerPage
from utils.helper import generate_unique_person, wait_for_page_load
from utils.test_data import (
    BASE_URL,
    BATCH_ACTIVITIES,
    QA_MUTATION_ALLOWED_BASE_URLS,
    get_centre_admin_credentials,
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

    current_password = page.get_by_role("textbox", name="Current Password *")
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
    try:
        email, password = get_centre_admin_credentials()
    except ValueError as error:
        pytest.fail(str(error), pytrace=False)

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


def _configure_new_centre(page: Page, centre_name: str) -> None:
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

    page.get_by_role("combobox", name="---------Select----------").click()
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
    page.get_by_role("textbox", name="Joining Code Quantity *").fill(str(quantity))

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


def _add_trainee(
    trainee_page: TraineePage,
    *,
    prefix: str,
    user_type: str,
) -> None:
    data = generate_unique_person(prefix)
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


def _create_batch(batch_page: BatchPage, batch_name: str) -> None:
    batch_page.open_activity_plan()
    batch_page.open_batches()
    batch_page.click_add_batch()
    batch_page.enter_batch_name(batch_name)
    batch_page.fill_location("QA Test Ground")
    batch_page.select_frequency("Daily")
    batch_page.enter_dates()
    batch_page.enter_start_time("05:00")
    batch_page.select_duration(hours="01", minutes="00")
    batch_page.enable_active()
    batch_page.select_activities(BATCH_ACTIVITIES)
    batch_page.save_batch()
    batch_page.search_batch(batch_name)
    batch_page.expect_batch_exists(batch_name)


def _validate_setup_environment() -> None:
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


@pytest.mark.centre
@pytest.mark.trainer
@pytest.mark.trainee
@pytest.mark.batch
@pytest.mark.camp
@pytest.mark.activity
@pytest.mark.centre_admin
@pytest.mark.admin_required
@pytest.mark.qa_mutation
def test_create_centre_training_setup(
    page: Page,
    centre_registration_page: CentreRegistrationPage,
    batch_page: BatchPage,
    camp_page: CampPage,
    device_page: DevicePage,
    trainer_page: TrainerPage,
    trainee_page: TraineePage,
) -> None:
    _validate_setup_environment()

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
        device_serial = REUSE_DEVICE_CODE or device_page.create_active_master_device()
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
        _configure_new_centre(page, centre_name)

    if RESUME_TRAINER_NAME:
        trainer_name = RESUME_TRAINER_NAME
        trainer_email = RESUME_TRAINER_EMAIL
    else:
        trainer_person = generate_unique_person("QATrainer")
        trainer_first_name = trainer_person["first_name"]
        trainer_last_name = trainer_person["last_name"]
        trainer_name = trainer_person["display_name"]
        trainer_email = trainer_person["email"]
        trainer_mobile = trainer_person["mobile"]

    _logout(page)
    _login_with_password_setup(page, owner_email, INITIAL_PASSWORD, NEW_PASSWORD)

    if not RESUME_TRAINER_NAME:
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

    record_id = uuid4().hex[:10]
    batch_name = RESUME_BATCH_NAME or f"QA Batch {record_id}"
    if RESUME_BATCH_NAME:
        batch_page.open_activity_plan()
        batch_page.open_batches()
        batch_page.search_batch(batch_name)
        batch_page.expect_batch_exists(batch_name)
        print(f"Reusing existing batch: {batch_name}")
    else:
        _create_batch(batch_page, batch_name)

    camp_name = RESUME_CAMP_NAME or f"QA Camp {record_id}"
    if RESUME_CAMP_NAME:
        camp_page.expect_camp_exists(camp_name)
        print(f"Reusing existing camp: {camp_name}")
    else:
        camp_page.create_camp(camp_name)

    for index in range(RESUME_CAMP_TRAINEE_COUNT, 3):
        _add_trainee(trainee_page, prefix=f"Camp{index}", user_type="Camp User")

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
