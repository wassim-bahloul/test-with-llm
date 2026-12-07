
import pytest

from automation.pages.login_page import LoginPage
from automation.utils.data_loader import load_test_cases
from automation.engine.executor import execute_test_case, prepare_test_case
from automation.engine.translator import (
    UnsupportedAutomationError,
    translate_test_case,
)
from automation.engine.verifier import (
    validate_expected_result,
    verify_expected_result,
)


ALL_CASES = load_test_cases()

CROSS_BROWSER_CASES = [
    case for case in ALL_CASES
    if case["id"] in ("TC-US-04-001", "TC-US-05-003")
]


@pytest.mark.crossbrowser
def test_login_across_browsers(driver):
    page = LoginPage(driver)

    page.open()
    page.login("standard_user", "secret_sauce")

    assert "inventory.html" in driver.current_url


@pytest.mark.crossbrowser
@pytest.mark.parametrize(
    "test_case",
    CROSS_BROWSER_CASES,
    ids=[case["id"] for case in CROSS_BROWSER_CASES],
)
def test_cart_and_checkout_across_browsers(driver, test_case):

    try:
        translate_test_case(test_case)
        validate_expected_result(test_case)
    except UnsupportedAutomationError as exc:
        pytest.skip(f"UNSUPPORTED: {exc}")

    try:
        prepare_test_case(driver, test_case, ALL_CASES)
        execute_test_case(driver, test_case)
    except UnsupportedAutomationError as exc:
        pytest.skip(f"UNSUPPORTED: {exc}")

    verify_expected_result(driver, test_case)
