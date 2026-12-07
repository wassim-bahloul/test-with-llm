
import time
import pytest

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


@pytest.mark.performance
def test_login_page_load_time(driver):
    start = time.perf_counter()

    driver.get("https://www.saucedemo.com/")

    WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.ID, "user-name"))
    )

    elapsed = time.perf_counter() - start

    print(f"\nLogin page load time: {elapsed:.3f} seconds")

    assert elapsed < 10, "Login page took too long to load"


@pytest.mark.performance
def test_repeated_cart_actions(driver):
    driver.get("https://www.saucedemo.com/")

    driver.find_element(By.ID, "user-name").send_keys("standard_user")
    driver.find_element(By.ID, "password").send_keys("secret_sauce")
    driver.find_element(By.ID, "login-button").click()

    wait = WebDriverWait(driver, 10)

    add_button = wait.until(
        EC.element_to_be_clickable(
            (By.CSS_SELECTOR, "[data-test='add-to-cart-sauce-labs-backpack']")
        )
    )

    for _ in range(3):
        add_button.click()

        remove_button = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-test='remove-sauce-labs-backpack']")
            )
        )
        remove_button.click()

        add_button = wait.until(
            EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "[data-test='add-to-cart-sauce-labs-backpack']")
            )
        )

    assert not driver.find_elements(
        By.CSS_SELECTOR, "[data-test='shopping-cart-badge']"
    )


@pytest.mark.performance
def test_invalid_login_input(driver):
    driver.get("https://www.saucedemo.com/")

    driver.find_element(By.ID, "user-name").send_keys("invalid_user")
    driver.find_element(By.ID, "password").send_keys("wrong_password")
    driver.find_element(By.ID, "login-button").click()

    error = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "[data-test='error']")
        )
    )

    assert error.is_displayed()
    assert "Username and password do not match" in error.text
