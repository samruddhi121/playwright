import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

import pytest
from playwright.sync_api import Page

from pages.login_page import LoginPage
from pages.dashboard_page import DashboardPage
from pages.trainee_page import TraineePage
from utils.test_data import USERS


@pytest.fixture(scope="session")
def browser_type_launch_args():
    return {
        "headless": False,
        "args": ["--start-maximized"],
    }


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args):
    return {
        **browser_context_args,
        "no_viewport": True,
    }


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    return LoginPage(page)


@pytest.fixture
def dashboard_page(page: Page) -> DashboardPage:
    return DashboardPage(page)


@pytest.fixture
def trainee_page(page: Page) -> TraineePage:
    return TraineePage(page)


@pytest.fixture
def logged_in_page(page: Page) -> Page:
    """Returns a page already logged in as admin."""
    lp = LoginPage(page)
    lp.goto()
    lp.login(USERS["admin"]["email"], USERS["admin"]["password"])
    return page


def test_browser_size(page):
    print("Viewport:", page.viewport_size)

    size = page.evaluate("""
    () => ({
        outerWidth: window.outerWidth,
        outerHeight: window.outerHeight,
        innerWidth: window.innerWidth,
        innerHeight: window.innerHeight
    })
    """)

    print("Browser Size:", size)