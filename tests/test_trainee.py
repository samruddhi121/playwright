from datetime import datetime
from playwright.sync_api import Page, expect
import os
from pathlib import Path
from openpyxl import load_workbook
import random
import string
import uuid
from datetime import date, timedelta


def test_add_trainee_type_1(
    page: Page,
    trainee_page
) -> None:

    # Generate unique trainee data for Type 1 test
    run_id = ''.join(random.choices(string.ascii_letters, k=6))

    first_name = f"JoiningCode{run_id}"
    last_name = ''.join(random.choices(string.ascii_letters, k=7))
    display_name = f"{first_name} {last_name}"

    email = f"type1qa.{uuid.uuid4().hex[:8]}@yopmail.com"
    mobile = "9" + str(random.randint(100000000, 999999999))

    trainee_page.login()

    # Open Joining Code and add trainee
    trainee_page.click_add_trainee()

    # Fill Type 1 trainee
    trainee_page.complete_type_1_trainee(
        title="Miss",
        first_name=first_name,
        last_name=last_name,
        display_name=display_name,
        gender="Female",
        weight="67",
        height="145",
        specialization="Cricket-Right Hand Batsman & Wicketkeeper",
        email=email,
        mobile=mobile
    )

    # Verify trainee was actually created
    trainee_page.search_trainee(display_name)
    trainee_page.expect_trainee_exists(display_name)


def test_add_trainee_from_trainee_list(
    page: Page,
    trainee_page
) -> None:

    # Generate unique trainee data for Trainee List test
    run_id = ''.join(random.choices(string.ascii_letters, k=6))

    first_name = f"AddTrainee{run_id}"
    last_name = ''.join(random.choices(string.ascii_letters, k=7))
    display_name = f"{first_name} {last_name}"

    email = f"listqa.{uuid.uuid4().hex[:8]}@yopmail.com"
    mobile = "9" + str(random.randint(100000000, 999999999))

    trainee_page.login()

    # Open Add Trainee from Trainee List
    trainee_page.click_add_trainee_from_trainee_list()

    # Fill Type 1 trainee form
    trainee_page.complete_type_1_trainee(
        title="Miss",
        first_name=first_name,
        last_name=last_name,
        display_name=display_name,
        gender="Female",
        weight="80",
        height="180",
        specialization="Cricket-Right Hand Leg Spinner",
        email=email,
        mobile=mobile
    )

    # Verify trainee was actually created
    trainee_page.search_trainee(display_name)
    trainee_page.expect_trainee_exists(display_name)


def test_add_trainee_type_3_bulk_upload(page: Page, pytestconfig):
        number_of_trainees = int(pytestconfig.getoption("--trainee-count"))
        
        page.goto("http://dbtm-stage-admin.coditech.co.in/")

        page.get_by_role(
            "textbox",
            name="Email Address/Username *"
        ).fill("tiaagrawal@yopmail.com")

        page.get_by_role(
            "textbox",
            name="Password *"
        ).fill("User@123")

        page.get_by_role(
            "button",
            name="Log In "
        ).click()

        page.get_by_role(
            "link",
            name=" Trainee Details "
        ).click()

        page.get_by_role(
            "link",
            name=" Trainees"
        ).click()

        page.get_by_role(
            "link",
            name=" Upload Trainee"
        ).click()
        page.wait_for_timeout(2000)

        print("\n--- VISIBLE BUTTONS ---")
        for button in page.get_by_role("button").all():
            if button.is_visible():
                print("BUTTON:", repr(button.inner_text()))

        print("\n--- VISIBLE LINKS ---")
        for link in page.get_by_role("link").all():
            if link.is_visible():
                print("LINK:", repr(link.inner_text()))

        page.get_by_role(
            "button",
            name=" Download Template"
        ).click()

        page.get_by_role(
            "textbox",
            name="Enter number of trainees"
        ).click()

        page.get_by_role(
        "textbox",
        name="Enter number of trainees"
    ).fill(str(number_of_trainees))

        trainer_dropdown = page.locator(
    "#select2-GeneralTrainerMasterId-container"
)

        expect(trainer_dropdown).to_be_visible(timeout=10000)

        trainer_dropdown.click()

        page.get_by_role(
            "treeitem",
            name="Tia Agrawal (Self)",
            exact=True
        ).click()

        with page.expect_download() as download_info:

            page.locator(
                "#DownloadTemplateContentId"
            ).get_by_role(
                "button",
                name=" Download Template"
            ).click()

        download = download_info.value

        downloaded_path = download.path()

        template_path = str(
            Path(downloaded_path).with_suffix(".xlsx")
        )

        os.rename(
            downloaded_path,
            template_path
        )

        print(
            f"\nDownloaded template: {template_path}"
        )

        workbook = load_workbook(template_path)
        sheet = workbook.active
        run_id = ''.join(random.choices(string.ascii_letters, k=6))
        search_keyword = f"BulkQA{run_id}"

        trainees = []

        for i in range(number_of_trainees):

            first_name = f"{search_keyword}Trainee"
            last_name = ''.join(random.choices(string.ascii_letters, k=7))

            display_name = f"{first_name} {last_name}"

            email = f"{search_keyword.lower()}.{uuid.uuid4().hex[:8]}@yopmail.com"

            mobile = "9" + str(random.randint(100000000, 999999999))

            gender = "Male" if i % 2 == 0 else "Female"
            title = "Mr" if gender == "Male" else "Miss"

            dob = (date(2005, 1, 1) + timedelta(days=random.randint(0, 1200))).strftime("%Y-%m-%d")

            height = random.randint(155, 185)
            weight = random.randint(50, 80)

            trainees.append(
                (
                    title,
                    first_name,
                    last_name,
                    display_name,
                    email,
                    mobile,
                    gender,
                    dob,
                    height,
                    weight
                )
            )

        print(f"\nSearch keyword for this upload: {search_keyword}")
        print(f"Number of trainees generated: {number_of_trainees}")

        for i, trainee in enumerate(trainees, start=1):
                row = i + 1

                title, first_name, last_name, display_name, email, mobile, gender, dob, height, weight = trainee

                sheet[f"B{row}"] = title
                sheet[f"C{row}"] = first_name
                sheet[f"E{row}"] = last_name
                sheet[f"F{row}"] = display_name
                sheet[f"G{row}"] = email
                sheet[f"H{row}"] = "+91"
                sheet[f"I{row}"] = mobile
                sheet[f"J{row}"] = gender
                sheet[f"K{row}"] = dob
                sheet[f"L{row}"] = height
                sheet[f"M{row}"] = weight
                sheet[f"N{row}"] = "Cricket-Right Hand Leg Spinner"
                sheet[f"P{row}"] = "tia batch"


        workbook.save(template_path)

        print("\nTrainee data added to Excel.")
        print(f"Excel ready for upload: {template_path}")

        page.locator(
            "#TraineeFile"
        ).set_input_files(
            template_path
        )

        page.get_by_role(
            "button",
            name=" Upload File"
        ).click()

        page.wait_for_timeout(3000)

        print(
    "\nUpload modal visible:",
    page.locator("#TraineePopupId").is_visible()
)
        # Search uploaded trainees
        page.locator("#DataTables_SearchById").click()

        page.locator(
            "#DataTables_SearchById"
        ).fill(search_keyword)

        page.locator("#DataTables_SearchButton").click()

        page.wait_for_timeout(2000)
        # Screenshot after searching uploaded trainees
        report_folder = Path("reports")
        report_folder.mkdir(exist_ok=True)

        screenshot_path = report_folder / "trainee_list_after_search.png"

        page.screenshot(
            path=str(screenshot_path),
            full_page=True
        )
        # ==========================================
        # BULK TRAINEE UPLOAD REPORT
        # ==========================================

        report_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        report_file_time = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

        report_folder = Path("reports")
        report_folder.mkdir(exist_ok=True)

        report_path = report_folder / f"bulk_upload_report_{report_file_time}.html"


        results = []

        for trainee in trainees:

            display_name = trainee[3]

            if page.get_by_text(display_name, exact=False).count() > 0:
                status = "PASS"
                result_text = "ADDED"
                print(f"✓ {display_name} - ADDED")
            else:
                status = "FAIL"
                result_text = "NOT FOUND"
                print(f"✗ {display_name} - NOT FOUND")

            results.append(
                {
                    "name": display_name,
                    "status": status,
                    "result": result_text
                }
            )


        found_count = sum(
            1 for result in results
            if result["status"] == "PASS"
        )

        failed_count = len(results) - found_count

        overall_status = "PASS" if failed_count == 0 else "FAIL"

        rows = ""

        for result in results:
            status_class = "badge-pass" if result["status"] == "PASS" else "badge-fail"
            rows += f"""
                    <tr>
                        <td>{result["name"]}</td>
                        <td>{result["result"]}</td>
                        <td><span class="badge {status_class}">{result["status"]}</span></td>
                    </tr>
            """
def test_add_trainee_type_4_free_registration(
    page: Page,
    trainee_page
) -> None:

    run_id = ''.join(
        random.choices(
            string.ascii_letters,
            k=6
        )
    )

    first_name = f"FreeReg{run_id}"
    last_name = ''.join(
        random.choices(
            string.ascii_letters,
            k=7
        )
    )

    display_name = f"{first_name} {last_name}"

    email = f"freereg.{uuid.uuid4().hex[:8]}@yopmail.com"

    mobile = "9" + str(
        random.randint(
            100000000,
            999999999
        )
    )

    # Login
    trainee_page.login()

    # Get joining code automatically
    trainee_page.open_joining_code_list()

    joining_code = trainee_page.get_first_joining_code()

    print(
        f"\nJoining Code captured: {joining_code}"
    )

    # Logout
    trainee_page.logout()

    # Open Free Registration
    trainee_page.open_free_registration()

    # Enter captured joining code
    trainee_page.enter_joining_code(
        joining_code
    )

    # Complete registration
    trainee_page.complete_free_registration(
        title="Miss",
        first_name=first_name,
        last_name=last_name,
        display_name=display_name,
        gender="Female",
        email=email,
        mobile=mobile
    )

       