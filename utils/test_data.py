import os

environment= "qa"
DEFAULT_BASE_URL = "http://dbtm-"+environment+"-admin.poweredsportstech.com/"
BASE_URL = os.getenv("PLAYWRIGHT_BASE_URL", DEFAULT_BASE_URL).rstrip("/") + "/"
QA_MUTATION_ALLOWED_BASE_URLS = frozenset(
    {
        "http://dbtm-qa-admin.poweredsportstech.com/",
        "http://dbtm-stage-admin.poweredsportstech.com/",
        "https://dbtm-stage-admin.poweredsportstech.com/",
    }
)
BATCH_ACTIVITIES = tuple(
    activity.strip()
    for activity in os.getenv(
        "PLAYWRIGHT_BATCH_ACTIVITIES",
        "2Gate 10 Meter Sprint (0-10)",
    ).split(",")
    if activity.strip()
)

USERS = {
    "admin": {
        "email": os.getenv("PLAYWRIGHT_ADMIN_EMAIL", "tiaagrawal@yopmail.com"),
        "password": os.getenv("PLAYWRIGHT_ADMIN_PASSWORD", "User@123"),
        "display_name": os.getenv("PLAYWRIGHT_ADMIN_DISPLAY_NAME", "Tia Agrawal"),
    }
}

ROLES = {
    "all": "All",
    "centre_owner": "Centre Owner",
    "trainer": "Trainer",
    "trainee": "Trainee",
}

TRAINERS = {
    "rohit_sharma": "Rohit Sharma",
}