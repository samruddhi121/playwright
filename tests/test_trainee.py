from playwright.sync_api import Page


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