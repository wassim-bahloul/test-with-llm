
import pytest

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


VIEWPORTS = [
    (375, 667, "mobile"),
    (768, 1024, "tablet"),
    (1366, 768, "laptop"),
    (1920, 1080, "desktop"),
]


@pytest.mark.responsive
@pytest.mark.parametrize(
    "width,height,device",
    VIEWPORTS,
    ids=[item[2] for item in VIEWPORTS],
)
def test_login_responsive(driver, width, height, device):
    driver.set_window_size(width, height)
    driver.get("https://www.saucedemo.com/")

    wait = WebDriverWait(driver, 10)

    username = wait.until(
        EC.visibility_of_element_located((By.ID, "user-name"))
    )
    password = driver.find_element(By.ID, "password")
    login_button = driver.find_element(By.ID, "login-button")

    assert username.is_displayed(), f"Username field not visible on {device}"
    assert password.is_displayed(), f"Password field not visible on {device}"
    assert login_button.is_displayed(), f"Login button not visible on {device}"

    assert username.size["width"] > 0
    assert password.size["width"] > 0
    assert login_button.size["width"] > 0
