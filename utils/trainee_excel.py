from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, timedelta
from pathlib import Path
import random

from openpyxl import load_workbook

from utils.helper import generate_unique_person
from utils.test_data import DEFAULT_BATCH_NAME


def build_bulk_trainees(
    count: int,
    *,
    search_prefix: str = "BulkQA",
    batch_name: str = DEFAULT_BATCH_NAME,
    trainer_name: str = "",
    specialization: str = "Cricket-Right Hand Leg Spinner",
) -> list[dict[str, str]]:
    """Build a list of unique trainee dictionaries for bulk Excel upload."""
    if count <= 0:
        raise ValueError("Trainee count must be at least 1.")

    records: list[dict[str, str]] = []
    for index in range(count):
        person = generate_unique_person(search_prefix, email_domain="yopmail.com")
        gender = "Male" if index % 2 == 0 else "Female"
        title = "Mr" if gender == "Male" else "Miss"
        dob = (date(2005, 1, 1) + timedelta(days=random.randint(0, 1200))).strftime(
            "%Y-%m-%d"
        )
        records.append(
            {
                "title": title,
                "first_name": person["first_name"],
                "middle_name": "",
                "last_name": person["last_name"],
                "display_name": person["display_name"],
                "email": person["email"],
                "calling_code": "+91",
                "mobile": person["mobile"],
                "gender": gender,
                "dob": dob,
                "height": str(random.randint(155, 185)),
                "weight": str(random.randint(50, 80)),
                "specialization": specialization,
                "trainer": trainer_name,
                "batch": batch_name,
                "school": "",
                "age_group": "",
            }
        )
    return records


def prepare_trainee_excel(
    template_path: str,
    output_path: str,
    *,
    trainees: Sequence[Mapping[str, str]] | None = None,
    count: int = 2,
) -> str:
    """Populate a downloaded Upload Trainee Excel template while preserving column A."""
    workbook = load_workbook(template_path)
    worksheet = (
        workbook["Upload Trainee"]
        if "Upload Trainee" in workbook.sheetnames
        else workbook.active
    )

    rows = list(trainees) if trainees is not None else build_bulk_trainees(count)
    column_order = (
        "title",
        "first_name",
        "middle_name",
        "last_name",
        "display_name",
        "email",
        "calling_code",
        "mobile",
        "gender",
        "dob",
        "height",
        "weight",
        "specialization",
        "trainer",
        "batch",
        "school",
        "age_group",
    )

    for row_number, trainee in enumerate(rows, start=2):
        # Column A holds the pre-generated joining code from the downloaded template.
        for offset, key in enumerate(column_order, start=2):
            worksheet.cell(row=row_number, column=offset).value = trainee.get(key, "")

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(target)
    return str(target.resolve())
