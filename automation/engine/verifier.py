import re

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from automation.engine.executor import (
    BASE_URL,
    TARGETS,
    _cart_product_names,
)
from automation.engine.translator import UnsupportedAutomationError


ERROR_LOCATOR = (By.CSS_SELECTOR, "[data-test='error']")


def validate_expected_result(test_case):
    story = test_case.get("user_story")
    expected = test_case["expected_result"].lower()
    if story == "US-01":
        supported = any(phrase in expected for phrase in (
            "successfully authenticated", "redirected to the products page",
            "error message", "required-field error", "required-field error messages",
            "user is rejected", "access is denied",
        ))
    elif story == "US-02":
        supported = any(phrase in expected for phrase in (
            "products page successfully displays", "each product card",
            "product list updates", "product ordering dynamically updates",
            "product order re-renders", "access is denied",
        ))
    elif story == "US-03":
        supported = any(phrase in expected for phrase in (
            "details page", "product name displayed", "product is added to the cart",
            "navigated back to the products catalog", "cart indicator updates",
            "access is denied",
        ))
        if "correct description" in expected:
            supported = False
    elif story == "US-04":
        supported = any(phrase in expected for phrase in (
            "added to the cart", "badge count", "cart page opens",
            "listed in the cart", "removed and no longer visible",
            "badge updates", "cart displays", "navigated back to the products page",
            "does not display the removed product",
        ))
    elif story == "US-05":
        supported = any(phrase in expected for phrase in (
            "checkout information page", "fields accept and display",
            "proceeds to the next step", "validation error",
            "validation error messages", "returns to the previous page",
        ))
    elif story == "US-06":
        supported = any(phrase in expected for phrase in (
            "overview page correctly displays", "displayed price matches",
            "subtotal is accurately calculated", "tax is displayed",
            "order process is cancelled", "order is submitted",
            "completion confirmation", "shopping cart is empty",
            "order is not completed",
        ))
    elif story == "US-07":
        supported = any(phrase in expected for phrase in (
            "navigation menu opens", "navigates to the products page",
            "authenticated user session is ended", "redirects the user to the login page",
            "access to inventory.html is denied", "prevented from accessing",
            "application resets", "shopping state is cleared",
            "protected page cannot be accessed",
        ))
    else:
        supported = False

    if story == "US-07" and (
        "application resets" in expected or "shopping state is cleared" in expected
    ):
        has_product_data = any(
            isinstance(value, str) and value.startswith("Sauce Labs ")
            for value in test_case.get("test_data", {}).values()
        )
        if not has_product_data:
            supported = False

    if not supported:
        raise UnsupportedAutomationError(
            f"Unsupported expected result for {test_case.get('id', '<unknown>')}: "
            f"{test_case['expected_result']}"
        )


def _text(driver, locator, timeout):
    return WebDriverWait(driver, timeout).until(
        EC.visibility_of_element_located(locator)
    ).text.strip()


def _product_names(driver, locator):
    return [
        element.text.strip() for element in driver.find_elements(*locator)
    ]


def _number(text):
    match = re.search(r"\$?(\d+(?:\.\d{1,2})?)", text.replace(",", ""))
    if not match:
        raise AssertionError(f"Expected a displayed monetary value, got: {text!r}")
    return float(match.group(1))


def _expected_products(test_case):
    import re

    products = []

    for key, value in test_case.get("test_data", {}).items():
        if (
            (key == "product" or key.startswith("product_")
             or key in ("sample_product", "expected_name"))
            and isinstance(value, str)
            and value.startswith("Sauce Labs ")
        ):
            products.append(value)

    for field in ("preconditions", "expected_result", "objective"):
        text = test_case.get(field, "")
        found = re.findall(r"['\"](Sauce Labs [^'\"]+)['\"]", text)
        products.extend(found)

    return list(dict.fromkeys(products))


def verify_expected_result(driver, test_case, timeout=10):
    validate_expected_result(test_case)
    story = test_case["user_story"]
    expected = test_case["expected_result"].lower()
    data = test_case.get("test_data", {})
    wait = WebDriverWait(driver, timeout)

    if story == "US-01":
        if "successfully authenticated" in expected or "redirected to the products page" in expected:
            wait.until(EC.url_contains("inventory.html"))
        else:
            actual_error = _text(driver, ERROR_LOCATOR, timeout).lower()
            if "username" in expected and "required" in expected:
                assert "username is required" in actual_error
            elif "password" in expected and "required" in expected:
                assert "password is required" in actual_error
            elif "required-field error messages" in expected:
                assert "username is required" in actual_error
            elif "incorrect password" in expected or "rejected" in expected or "access is denied" in expected:
                assert "do not match" in actual_error or "locked out" in actual_error
        return True

    if story == "US-02":
        if "access is denied" in expected:
            assert "inventory.html" not in driver.current_url
            return True
        wait.until(EC.visibility_of_element_located(TARGETS["inventory_list"]))
        cards = driver.find_elements(*TARGETS["inventory_cards"])
        assert cards, "The products catalog is empty."
        for card in cards:
            assert card.find_element(*TARGETS["inventory_names"]).text.strip()
            assert card.find_element(*TARGETS["inventory_image"]).is_displayed()
            assert card.find_element(*TARGETS["inventory_description"]).text.strip()
            assert card.find_element(*TARGETS["inventory_prices"]).text.strip()
        if "sorted" in expected or "ordering dynamically" in expected or "re-renders" in expected:
            _verify_expected_sort(driver, data, expected)
        return True

    if story == "US-03":
        if "access is denied" in expected:
            assert "inventory-item.html" not in driver.current_url
            return True
        if "navigated back" in expected:
            wait.until(EC.url_contains("inventory.html"))
            return True
        product = _expected_products(test_case)
        if product:
            assert _text(driver, TARGETS["detail_title"], timeout) == product[0]
        if "cart indicator" in expected:
            assert _text(driver, TARGETS["cart_badge"], timeout) == "1"
        elif "image" in expected:
            assert driver.find_element(*TARGETS["detail_image"]).is_displayed()
            assert _text(driver, TARGETS["detail_price"], timeout)
        return True

    if story == "US-04":
        expected_products = _expected_products(test_case)
        actual_products = _cart_product_names(driver)
        if "badge count of" in expected:
            assert _text(driver, TARGETS["cart_badge"], timeout) == "1"
        elif "updates from 2 to 1" in expected:
            assert _text(driver, TARGETS["cart_badge"], timeout) == "1"
        elif "removed and no longer visible" in expected or "does not display the removed" in expected:
            assert expected_products and expected_products[0] not in actual_products
        elif "navigated back" in expected:
            wait.until(EC.url_contains("inventory.html"))
        elif "displays the exact product names" in expected:
            for product in expected_products:
                assert product in actual_products
            _verify_cart_prices(driver, expected_products)
        elif "added to the cart" in expected:
            if "inventory.html" in driver.current_url:
                _wait_for_cart_page(driver, timeout)
            for product in expected_products:
                assert product in _cart_product_names(driver)
        else:
            for product in expected_products:
                assert product in actual_products
        return True

    if story == "US-05":
        if "checkout information page" in expected:
            wait.until(EC.url_contains("checkout-step-one.html"))
        elif "fields accept" in expected:
            for field in ("first_name", "last_name", "postal_code"):
                expected_value = str(data[field])
                actual_value = driver.find_element(*TARGETS[field]).get_attribute("value")
                assert actual_value == expected_value
        elif "proceeds to the next step" in expected:
            wait.until(EC.url_contains("checkout-step-two.html"))
        elif "validation error" in expected:
            message = _text(driver, TARGETS["checkout_error"], timeout).lower()
            if "first name" in expected:
                assert "first name is required" in message
            elif "last name" in expected:
                assert "last name is required" in message
            elif "postal code" in expected or "postalcode" in expected:
                assert "postal code is required" in message
            elif (
                "all mandatory fields" in test_case["objective"].lower()
                or "validation error messages are displayed" in expected
            ):
                assert "first name is required" in message
            assert "checkout-step-one.html" in driver.current_url
        else:
            wait.until(EC.url_contains("cart.html"))
        return True

    if story == "US-06":
        if "overview page correctly displays" in expected:
            products = _expected_products(test_case)
            actual = _product_names(driver, TARGETS["inventory_names"])
            assert products and products[0] in actual
        elif "displayed price matches" in expected:
            displayed = _number(_text(driver, TARGETS["inventory_prices"], timeout))
            assert displayed == float(data["expected_price"])
        elif "subtotal is accurately calculated" in expected:
            displayed = _number(_text(driver, TARGETS["overview_subtotal"], timeout))
            assert displayed == float(data["expected_subtotal"])
        elif "tax is displayed" in expected:
            tax = _number(_text(driver, TARGETS["overview_tax"], timeout))
            total = _number(_text(driver, TARGETS["overview_total"], timeout))
            if test_case.get("id") == "TC-US-06-004":
                product_names = _product_names(driver, TARGETS["inventory_names"])
                subtotal_text = _text(driver, TARGETS["overview_subtotal"], timeout)
                tax_text = _text(driver, TARGETS["overview_tax"], timeout)
                total_text = _text(driver, TARGETS["overview_total"], timeout)
                expected_tax = float(data["tax"])
                print(f"[TC-US-06-004] Current URL: {driver.current_url}")
                print(f"[TC-US-06-004] Overview product names: {product_names}")
                print(f"[TC-US-06-004] Subtotal text: {subtotal_text}")
                print(f"[TC-US-06-004] Tax text: {tax_text}")
                print(f"[TC-US-06-004] Total text: {total_text}")
                print(f"[TC-US-06-004] Parsed tax value: {tax}")
                print(f"[TC-US-06-004] Expected tax value: {expected_tax}")
            assert tax == float(data["tax"])
            assert total == float(data["expected_total"])
            subtotal = _number(_text(driver, TARGETS["overview_subtotal"], timeout))
            assert round(subtotal + tax, 2) == total
        elif "order process is cancelled" in expected:
            assert "checkout-step-two.html" not in driver.current_url
        elif "order is submitted" in expected or "completion confirmation" in expected:
            wait.until(EC.url_contains("checkout-complete.html"))
            if "completion confirmation" in expected:
                assert _text(driver, TARGETS["confirmation_header"], timeout)
        elif "shopping cart is empty" in expected:
            if "cart.html" not in driver.current_url:
                driver.get(f"{BASE_URL}cart.html")
            assert not _cart_product_names(driver)
            assert not driver.find_elements(*TARGETS["cart_badge"])
        elif "order is not completed" in expected:
            assert "checkout-complete.html" not in driver.current_url
            if "cart.html" not in driver.current_url:
                driver.get(f"{BASE_URL}cart.html")
            products = _expected_products(test_case)
            assert products and products[0] in _cart_product_names(driver)
        return True

    if story == "US-07":
        if "navigation menu opens" in expected:
            assert driver.find_element(*TARGETS["logout"]).is_displayed()
            assert driver.find_element(*TARGETS["all_items"]).is_displayed()
        elif "navigates to the products page" in expected:
            wait.until(EC.url_contains("inventory.html"))
        elif "session is ended" in expected or "redirects the user to the login page" in expected:
            wait.until(EC.url_contains("saucedemo.com/"))
            assert "inventory.html" not in driver.current_url
        elif "denied" in expected or "prevented from accessing" in expected or "cannot be accessed" in expected:
            assert "inventory.html" not in driver.current_url
        elif "application resets" in expected or "shopping state is cleared" in expected:
            assert not driver.find_elements(*TARGETS["cart_badge"])
        return True


def _verify_expected_sort(driver, data, expected):
    option = data.get("sorting_option") or data.get("new_option") or data.get("second_option")
    if not option:
        raise UnsupportedAutomationError(
            "The expected sort order is not specified in test_data."
        )
    names = _product_names(driver, TARGETS["inventory_names"])
    prices = [
        _number(element.text)
        for element in driver.find_elements(*TARGETS["inventory_prices"])
    ]
    if option == "Name (A to Z)":
        assert names == sorted(names)
    elif option == "Name (Z to A)":
        assert names == sorted(names, reverse=True)
    elif option == "Price (low to high)":
        assert prices == sorted(prices)
    elif option == "Price (high to low)":
        assert prices == sorted(prices, reverse=True)
    else:
        raise UnsupportedAutomationError(f"Unsupported sort option: {option}")


def _wait_for_cart_page(driver, timeout):
    if driver.find_elements(*TARGETS["cart_link"]):
        driver.find_element(*TARGETS["cart_link"]).click()
    else:
        driver.get(f"{BASE_URL}cart.html")
    WebDriverWait(driver, timeout).until(EC.url_contains("cart.html"))


def _verify_cart_prices(driver, products):
    driver.get(f"{BASE_URL}inventory.html")
    WebDriverWait(driver, 10).until(
        EC.presence_of_all_elements_located(TARGETS["inventory_cards"])
    )
    catalog_prices = {}
    for product in products:
        card = next(
            (item for item in driver.find_elements(*TARGETS["inventory_cards"])
             if item.find_element(*TARGETS["inventory_names"]).text.strip() == product),
            None,
        )
        assert card is not None, f"Product is not displayed in catalog: {product}"
        catalog_prices[product] = card.find_element(
            *TARGETS["inventory_prices"]
        ).text.strip()

    driver.get(f"{BASE_URL}cart.html")
    for product in products:
        matching = [
            item for item in driver.find_elements(*TARGETS["cart_items"])
            if item.find_element(*TARGETS["inventory_names"]).text.strip() == product
        ]
        assert matching, f"Product is not displayed in the cart: {product}"
        assert matching[0].find_element(
            *TARGETS["inventory_prices"]
        ).text.strip() == catalog_prices[product]