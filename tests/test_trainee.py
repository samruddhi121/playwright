from playwright.sync_api import Page, expect
import os
from pathlib import Path
from openpyxl import load_workbook


def test_add_trainee_type_1(
    page: Page,
    trainee_page
) -> None:

    # Login first
    trainee_page.login()

    # Open Joining Code and add trainee
    trainee_page.click_add_trainee()

    # Fill Type 1 trainee
    trainee_page.complete_type_1_trainee(
        title="Miss",
        first_name="malika",
        last_name="jha",
        display_name="malika",
        gender="Female",
        weight="67",
        height="145",
        specialization="Cricket-Right Hand Batsman & Wicketkeeper",
        email="malikajha@yopmail.com",
        mobile="4856767766"
    )

    # Verify trainee was actually created
    trainee_page.search_trainee("malika")
    trainee_page.expect_trainee_exists("malika")


def test_add_trainee_from_trainee_list(
    page: Page,
    trainee_page
) -> None:

    trainee_page.login()

    # Open Add Trainee from Trainee List
    trainee_page.click_add_trainee_from_trainee_list()

    # Fill the same Type 1 trainee form
    trainee_page.complete_type_1_trainee(
        title="Miss",
        first_name="mihika",
        last_name="kale",
        display_name="mihika",
        gender="Female",
        weight="80",
        height="180",
        specialization="Cricket-Right Hand Leg Spinner",
        email="mihikakale@yopmail.com",
        mobile="2837373737"
    )


def test_add_trainee_type_3_bulk_upload(page: Page):

    page.goto("http://dbtm-stage-admin.coditech.co.in/")

    page.get_by_role(
        "textbox",
        name="Email Address/Username *"
    ).fill("gajendrapardhi18@yopmail.com")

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
    ).fill("10")

    page.get_by_role(
        "combobox",
        name="Aniket Garg"
    ).click()

    page.get_by_role(
        "treeitem",
        name="Gajendra Pardhi (Self)"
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

        # fill data
    trainees = [
    ("Mr", "BulkTestNewOneKunal", "Mehta", "BulkTestNewOneKunal Mehta", "bulktestnewonekunal@yopmail.com", "9000000061", "Male", "2006-03-12", 174, 67),
    ("Miss", "BulkTestNewOneAnanya", "Rao", "BulkTestNewOneAnanya Rao", "bulktestnewoneananya@yopmail.com", "9000000062", "Female", "2007-05-24", 160, 53),
    ("Mr", "BulkTestNewOneRohit", "Singh", "BulkTestNewOneRohit Singh", "bulktestnewonerohit@yopmail.com", "9000000063", "Male", "2005-11-08", 179, 73),
    ("Miss", "BulkTestNewOneKavya", "Nair", "BulkTestNewOneKavya Nair", "bulktestnewonekavya@yopmail.com", "9000000064", "Female", "2008-01-16", 159, 51),
    ("Mr", "BulkTestNewOneManish", "Verma", "BulkTestNewOneManish Verma", "bulktestnewonemanish@yopmail.com", "9000000065", "Male", "2006-08-27", 176, 69),
    ("Miss", "BulkTestNewOneIsha", "Shah", "BulkTestNewOneIsha Shah", "bulktestnewoneisha@yopmail.com", "9000000066", "Female", "2007-10-03", 163, 56),
    ("Mr", "BulkTestNewOneNikhil", "Desai", "BulkTestNewOneNikhil Desai", "bulktestnewonenikhil@yopmail.com", "9000000067", "Male", "2005-06-21", 181, 76),
    ("Miss", "BulkTestNewOneMeera", "Joshi", "BulkTestNewOneMeera Joshi", "bulktestnewonemeera@yopmail.com", "9000000068", "Female", "2008-04-11", 157, 49),
    ("Mr", "BulkTestNewOneArjun", "Kapoor", "BulkTestNewOneArjun Kapoor", "bulktestnewonearjun@yopmail.com", "9000000069", "Male", "2006-12-17", 177, 71),
    ("Miss", "BulkTestNewOneTanvi", "Mishra", "BulkTestNewOneTanvi Mishra", "bulktestnewonetanvi@yopmail.com", "9000000070", "Female", "2007-09-29", 161, 55),
]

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
        sheet[f"P{row}"] = "Live Samruddhi Batch"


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

    page.screenshot(
        path="bulk_upload_result.png",
        full_page=True
    )