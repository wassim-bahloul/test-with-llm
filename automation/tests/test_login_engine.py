from selenium.webdriver.common.by import By

from automation.utils.data_loader import get_test_case_by_id
from automation.engine.executor import execute_test_case


def test_login_with_json(driver):

    test_case = get_test_case_by_id("TC-US-01-001")

    print("\nTEST DATA:", test_case.get("test_data"))

    execute_test_case(driver, test_case)

    print("\nCURRENT URL:", driver.current_url)

    errors = driver.find_elements(
        By.CSS_SELECTOR, "[data-test='error']"
    )

    if errors:
        print("\nSAUCEDEMO ERROR:", errors[0].text)

    assert "inventory.html" in driver.current_url