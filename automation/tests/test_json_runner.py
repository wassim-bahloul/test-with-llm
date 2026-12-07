import pytest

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


@pytest.mark.functional
@pytest.mark.parametrize(
    "test_case",
    ALL_CASES,
    ids=[case["id"] for case in ALL_CASES]
)
def test_json_case(driver, test_case):
    print(f"\nExecuting: {test_case['id']}")

    try:
        translate_test_case(test_case)
        validate_expected_result(test_case)
    except UnsupportedAutomationError as exc:
        pytest.skip(f"UNSUPPORTED: {exc}")

    try:
        prepare_test_case(driver, test_case, ALL_CASES)
    except UnsupportedAutomationError as exc:
        pytest.skip(f"UNSUPPORTED: {exc}")

    try:
        execute_test_case(driver, test_case)
    except UnsupportedAutomationError as exc:
        pytest.skip(f"UNSUPPORTED: {exc}")
    verify_expected_result(driver, test_case)
    print(f"PASSED: {test_case['id']}")