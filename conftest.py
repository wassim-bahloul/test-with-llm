
import pytest
from automation.utils.driver_factory import get_driver


def pytest_addoption(parser):
    parser.addoption(
        "--browser",
        action="store",
        default="chrome",
        help="Browser: chrome, firefox, or edge"
    )


@pytest.fixture
def driver(request):
    browser = request.config.getoption("--browser")

    browser_driver = get_driver(browser)
    browser_driver.maximize_window()

    yield browser_driver

    browser_driver.quit()
