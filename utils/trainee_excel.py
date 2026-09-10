from openpyxl import load_workbook
from pathlib import Path


def prepare_trainee_excel(
    template_path: str,
    output_path: str
) -> str:

    wb = load_workbook(template_path)
    ws = wb["Upload Trainee"]

    trainees = [
        {
            "title": "Miss",
            "first_name": "Mihika",
            "middle_name": "",
            "last_name": "Kale",
            "display_name": "Mihika",
            "email": "mihikakale2@yopmail.com",
            "calling_code": "+91",
            "mobile": "2837373737",
            "gender": "Female",
            "dob": "2000-01-07",
            "height": "180",
            "weight": "80",
            "specialization": "Cricket-Right Hand Leg Spinner",
            "trainer": "Gajendra Pardhi",
            "batch": "",
            "school": "",
            "age_group": ""
        },
        {
            "title": "Mr",
            "first_name": "Rahul",
            "middle_name": "",
            "last_name": "Sharma",
            "display_name": "Rahul",
            "email": "rahulsharma2@yopmail.com",
            "calling_code": "+91",
            "mobile": "2837373738",
            "gender": "Male",
            "dob": "2000-01-07",
            "height": "180",
            "weight": "80",
            "specialization": "Cricket-Right Hand Leg Spinner",
            "trainer": "Gajendra Pardhi",
            "batch": "",
            "school": "",
            "age_group": ""
        }
    ]

    for row_number, trainee in enumerate(trainees, start=2):

        # Keep joining code already present in downloaded template
        # Do not overwrite column A.

        ws.cell(row=row_number, column=2).value = trainee["title"]
        ws.cell(row=row_number, column=3).value = trainee["first_name"]
        ws.cell(row=row_number, column=4).value = trainee["middle_name"]
        ws.cell(row=row_number, column=5).value = trainee["last_name"]
        ws.cell(row=row_number, column=6).value = trainee["display_name"]
        ws.cell(row=row_number, column=7).value = trainee["email"]
        ws.cell(row=row_number, column=8).value = trainee["calling_code"]
        ws.cell(row=row_number, column=9).value = trainee["mobile"]
        ws.cell(row=row_number, column=10).value = trainee["gender"]
        ws.cell(row=row_number, column=11).value = trainee["dob"]
        ws.cell(row=row_number, column=12).value = trainee["height"]
        ws.cell(row=row_number, column=13).value = trainee["weight"]
        ws.cell(row=row_number, column=14).value = trainee["specialization"]
        ws.cell(row=row_number, column=15).value = trainee["trainer"]
        ws.cell(row=row_number, column=16).value = trainee["batch"]
        ws.cell(row=row_number, column=17).value = trainee["school"]
        ws.cell(row=row_number, column=18).value = trainee["age_group"]

    wb.save(output_path)

    return str(Path(output_path).resolve())