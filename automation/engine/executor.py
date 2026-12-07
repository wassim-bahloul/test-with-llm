import re

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select

from automation.engine.translator import (
    UnsupportedAutomationError,
    translate_test_case,
)


LOGIN_URL = "https://www.saucedemo.com/"
BASE_URL = LOGIN_URL

TARGETS = {
    "username": (By.ID, "user-name"),
    "password": (By.ID, "password"),
    "first_name": (By.ID, "first-name"),
    "last_name": (By.ID, "last-name"),
    "postal_code": (By.ID, "postal-code"),
    "login_button": (By.ID, "login-button"),
    "inventory_list": (By.CSS_SELECTOR, ".inventory_list"),
    "inventory_cards": (By.CSS_SELECTOR, ".inventory_item"),
    "inventory_names": (By.CSS_SELECTOR, ".inventory_item_name"),
    "inventory_prices": (By.CSS_SELECTOR, ".inventory_item_price"),
    "inventory_image": (By.CSS_SELECTOR, ".inventory_item_img img"),
    "inventory_description": (By.CSS_SELECTOR, ".inventory_item_desc"),
    "inventory_sort": (By.CSS_SELECTOR, "[data-test='product-sort-container']"),
    "detail_title": (By.CSS_SELECTOR, ".inventory_details_name"),
    "detail_description": (By.CSS_SELECTOR, ".inventory_details_desc"),
    "detail_price": (By.CSS_SELECTOR, ".inventory_details_price"),
    "detail_image": (By.CSS_SELECTOR, ".inventory_details_img"),
    "back_to_products": (By.CSS_SELECTOR, "[data-test='back-to-products']"),
    "cart_link": (By.CSS_SELECTOR, "[data-test='shopping-cart-link']"),
    "cart_badge": (By.CSS_SELECTOR, "[data-test='shopping-cart-badge']"),
    "cart_items": (By.CSS_SELECTOR, ".cart_item"),
    "checkout": (By.CSS_SELECTOR, "[data-test='checkout']"),
    "continue_shopping": (By.CSS_SELECTOR, "[data-test='continue-shopping']"),
    "checkout_continue": (By.CSS_SELECTOR, "[data-test='continue']"),
    "cancel": (By.CSS_SELECTOR, "[data-test='cancel']"),
    "finish": (By.CSS_SELECTOR, "[data-test='finish']"),
    "checkout_error": (By.CSS_SELECTOR, "[data-test='error']"),
    "overview_subtotal": (By.CSS_SELECTOR, "[data-test='subtotal-label']"),
    "overview_tax": (By.CSS_SELECTOR, "[data-test='tax-label']"),
    "overview_total": (By.CSS_SELECTOR, "[data-test='total-label']"),
    "confirmation_header": (By.CSS_SELECTOR, "[data-test='complete-header']"),
    "menu_button": (By.ID, "react-burger-menu-btn"),
    "menu_wrap": (By.ID, "bm-menu-wrap"),
    "all_items": (By.ID, "inventory_sidebar_link"),
    "logout": (By.ID, "logout_sidebar_link"),
    "reset_app_state": (By.ID, "reset_sidebar_link"),
}


def _wait(driver, timeout=10):
    return WebDriverWait(driver, timeout)


def _slug(product):
    return re.sub(r"[^a-z0-9]+", "-", product.lower()).strip("-")


def _product_card(driver, product, timeout=10):
    cards = _wait(driver, timeout).until(
        EC.presence_of_all_elements_located(TARGETS["inventory_cards"])
    )
    for card in cards:
        name = card.find_element(*TARGETS["inventory_names"]).text.strip()
        if name == product:
            return card
    raise AssertionError(f"Product is not displayed in the catalog: {product}")



def _product_button(card, product, action):
    if action == "add":
        selector = f"[data-test='add-to-cart-{_slug(product)}']"
    elif action == "remove":
        selector = f"[data-test='remove-{_slug(product)}']"
    else:
        raise UnsupportedAutomationError(
            f"Unsupported product button action: {action}"
        )

    return card.find_element(By.CSS_SELECTOR, selector)


def _cart_product_names(driver):
    return [
        item.find_element(*TARGETS["inventory_names"]).text.strip()
        for item in driver.find_elements(*TARGETS["cart_items"])
    ]


def _click_product(driver, product, timeout=10):
    card = _product_card(driver, product, timeout)
    observed_product = {
        "name": product,
        "price": card.find_element(*TARGETS["inventory_prices"]).text.strip(),
        "image": card.find_element(*TARGETS["inventory_image"]).get_attribute("src"),
    }
    details = card.find_element(*TARGETS["inventory_names"])
    details.click()
    _wait(driver, timeout).until(
        EC.visibility_of_element_located(TARGETS["detail_title"])
    )
    return observed_product


def _add_products(driver, products, timeout=10):
    for product in products:
        if "inventory-item.html" in driver.current_url:
            title = _wait(driver, timeout).until(
                EC.visibility_of_element_located(TARGETS["detail_title"])
            ).text.strip()
            if title != product:
                raise AssertionError(
                    f"Cannot add {product!r} from the product details page for {title!r}."
                )
            _wait(driver, timeout).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, "[data-test='add-to-cart']")
                )
            ).click()
            continue
        card = _product_card(driver, product, timeout)
        _product_button(card, product, "add").click()


def _remove_products(driver, products, timeout=10):
    for product in products:
        if "inventory-item.html" in driver.current_url:
            title = _wait(driver, timeout).until(
                EC.visibility_of_element_located(TARGETS["detail_title"])
            ).text.strip()
            if title != product:
                raise AssertionError(
                    f"Cannot remove {product!r} from the product details page for {title!r}."
                )
            _wait(driver, timeout).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, "[data-test='remove']")
                )
            ).click()
        elif "inventory.html" in driver.current_url:
            card = _product_card(driver, product, timeout)
            _product_button(card, product, "remove").click()
        else:
            matching_items = [
                item for item in driver.find_elements(*TARGETS["cart_items"])
                if item.find_element(*TARGETS["inventory_names"]).text.strip() == product
            ]
            if not matching_items:
                raise AssertionError(f"Product is not present in the cart: {product}")
            matching_items[0].find_element(
                By.CSS_SELECTOR, f"[data-test='remove-{_slug(product)}']"
            ).click()


def _click_target(driver, target, timeout=10):
    locator = TARGETS.get(target)
    if locator is None:
        raise UnsupportedAutomationError(f"Unsupported click target: {target}")
    _wait(driver, timeout).until(EC.element_to_be_clickable(locator)).click()


def _open_menu(driver, timeout=10):
    logout_links = driver.find_elements(*TARGETS["logout"])

    if logout_links and logout_links[0].is_displayed():
        return

    _click_target(driver, "menu_button", timeout)

    _wait(driver, timeout).until(
        EC.visibility_of_element_located(TARGETS["logout"])
    )


def execute_test_case(driver, test_case):
    plan = translate_test_case(test_case)
    test_data = test_case.get("test_data", {})
    if not driver.current_url or driver.current_url in ("about:blank", "data:,"):
        driver.get(LOGIN_URL)

    observations = {}

    for action in plan["actions"]:
        action_type = action["action"]
        target = action.get("target")
        if action_type == "type":
            element = _wait(driver).until(
                EC.visibility_of_element_located(TARGETS[target])
            )
            element.clear()
            value = test_data.get(target)
            if value is None:
                raise UnsupportedAutomationError(
                    f"Test data for field '{target}' is missing in "
                    f"{test_case.get('id', '<unknown>')}."
                )
            element.send_keys(str(value))
        elif action_type == "clear":
            element = _wait(driver).until(
                EC.visibility_of_element_located(TARGETS[target])
            )
            element.clear()
        elif action_type == "click":
            _click_target(driver, target)
        elif action_type == "navigate":
            urls = {
                "login_page": LOGIN_URL,
                "inventory_page": f"{BASE_URL}inventory.html",
            }
            if target == "product_details_url":
                path = action.get("value")
                if not path:
                    raise UnsupportedAutomationError(
                        f"Test data for the target product URL is missing in "
                        f"{test_case.get('id', '<unknown>')}."
                    )
                driver.get(f"{BASE_URL.rstrip('/')}/{path.lstrip('/')}")
            elif target in urls:
                driver.get(urls[target])
            else:
                raise UnsupportedAutomationError(f"Unsupported navigation target: {target}")
        elif action_type == "locate_menu_button":
            _wait(driver).until(
                EC.visibility_of_element_located(TARGETS["menu_button"])
            )
        elif action_type == "open_menu":
            _open_menu(driver)
        elif action_type == "open_cart":
            cart_links = driver.find_elements(*TARGETS["cart_link"])
            if cart_links:
                cart_links[0].click()
            else:
                driver.get(f"{BASE_URL}cart.html")
            _wait(driver).until(EC.url_contains("cart.html"))
        elif action_type == "inspect_catalog":
            _wait(driver).until(EC.visibility_of_element_located(TARGETS["inventory_list"]))
        elif action_type == "inspect_cart":
            _wait(driver).until(EC.url_contains("cart.html"))
        elif action_type == "inspect_menu":
                _wait(driver).until(EC.visibility_of_element_located(TARGETS["logout"]))
        elif action_type == "select_sort":
            select = Select(_wait(driver).until(
                EC.visibility_of_element_located(TARGETS["inventory_sort"])
            ))

            sort_values = {
                "name (a to z)": "az",
                "name (z to a)": "za",
                "price (low to high)": "lohi",
                "price (high to low)": "hilo",
            }

            value = action["value"].lower()

            if value not in sort_values:
                raise UnsupportedAutomationError(
                    f"Unsupported sorting option: {value}"
                )

            select.select_by_value(sort_values[value])
        elif action_type == "select_sort_and_assert":
            select = Select(_wait(driver).until(
                EC.visibility_of_element_located(TARGETS["inventory_sort"])
            ))

            sort_values = {
                "name (a to z)": "az",
                "name (z to a)": "za",
                "price (low to high)": "lohi",
                "price (high to low)": "hilo",
         }

            value = action["value"].lower()

            if value not in sort_values:
             raise UnsupportedAutomationError(
                f"Unsupported sorting option: {value}"
            )

            select.select_by_value(sort_values[value])
            _assert_sort(driver, action["value"])
        elif action_type == "assert_cart_count":
            assert _wait(driver).until(
                lambda active_driver: (
                    active_driver.find_element(*TARGETS["cart_badge"]).text.strip()
                    if active_driver.find_elements(*TARGETS["cart_badge"])
                    else None
                )
            ) == str(action["count"])
        elif action_type == "inspect_cart_badge":
            _wait(driver).until(
                EC.presence_of_element_located(TARGETS["cart_badge"])
            )
        elif action_type == "assert_sort":
            _assert_sort(driver, action.get("value"))
        elif action_type == "capture_product":
            card = _product_card(driver, action["product"])
            observations["product"] = {
                "name": action["product"],
                "price": card.find_element(*TARGETS["inventory_prices"]).text.strip(),
                "image": card.find_element(
                    *TARGETS["inventory_image"]
                ).get_attribute("src"),
            }
        elif action_type == "locate_product":
            _product_card(driver, action["product"])
        elif action_type == "open_product":
            observations["product"] = _click_product(driver, action["product"])
        elif action_type == "verify_product_details":
            _verify_detail_product(driver, action["product"], observations)
        elif action_type == "add_products":
            _add_products(driver, action["products"])
        elif action_type == "remove_products":
            _remove_products(driver, action["products"])
        elif action_type == "refresh":
            driver.refresh()
        elif action_type == "browser_back":
            driver.back()
        elif action_type == "ensure_overview":
            if "checkout-step-two.html" not in driver.current_url:
                raise UnsupportedAutomationError(
                    "The case requires the checkout overview precondition to be "
                    "established before its steps can run."
                )
        elif action_type == "inspect_overview":
            _wait(driver).until(EC.url_contains("checkout-step-two.html"))
        elif action_type == "inspect_checkout":
            _wait(driver).until(EC.url_contains("checkout-step-one.html"))
        elif action_type == "inspect_confirmation":
            _wait(driver).until(
                EC.visibility_of_element_located(TARGETS["confirmation_header"])
            )
        elif action_type == "noop":
            continue
        else:
            raise UnsupportedAutomationError(f"Unsupported action: {action_type}")



def _assert_sort(driver, option):
    if not option:
        raise UnsupportedAutomationError(
            "A sort-verification step does not identify a supported sort option."
        )

    normalized = option.strip().lower()

    names = [
        item.text.strip()
        for item in driver.find_elements(*TARGETS["inventory_names"])
    ]
    prices = [
        float(item.text.strip().replace("$", ""))
        for item in driver.find_elements(*TARGETS["inventory_prices"])
    ]

    if normalized in ("name (a to z)", "name (z to a)"):
        expected = sorted(
            names,
            reverse=(normalized == "name (z to a)")
        )
        assert names == expected, f"Products are not correctly sorted: {names}"

    elif normalized in ("price (low to high)", "price (high to low)"):
        expected = sorted(
            prices,
            reverse=(normalized == "price (high to low)")
        )
        assert prices == expected, f"Prices are not correctly sorted: {prices}"

    else:
        raise UnsupportedAutomationError(
            f"Unsupported sort option: {option}"
        )

def _verify_detail_product(driver, product, observations):
    title = _wait(driver).until(
        EC.visibility_of_element_located(TARGETS["detail_title"])
    ).text.strip()
    assert title == product
    if observations.get("product", {}).get("name") == product:
        price = driver.find_element(*TARGETS["detail_price"]).text.strip()
        image = driver.find_element(*TARGETS["detail_image"]).get_attribute("src")
        assert price == observations["product"]["price"]
        assert image == observations["product"]["image"]


def prepare_test_case(driver, test_case, all_cases):
    """Establish only preconditions backed by the JSON suite's declared data."""
    preconditions = test_case.get("preconditions", "").lower()
    requires_logout_setup = any(term in preconditions for term in (
        "completed logging out", "has logged out", "logged out and was redirected",
    ))
    if (("not logged" in preconditions or "no active session" in preconditions
         or "logged out" in preconditions or "unauthenticated" in preconditions)
            and not requires_logout_setup):
        driver.get(LOGIN_URL)
        return

    requires_login = any(term in preconditions for term in (
        "logged in", "authenticated", "checkout information page",
        "overview page", "checkout overview",
    )) or requires_logout_setup
    if not requires_login:
        return

    driver.get(LOGIN_URL)
    credentials = next(
        (case.get("test_data", {}) for case in all_cases
         if case.get("id") == "TC-US-01-001"),
        {},
    )
    username = test_case.get("test_data", {}).get("username") or credentials.get("username")
    password = credentials.get("password")
    if not username or not password:
        raise UnsupportedAutomationError(
            f"Cannot establish the authenticated precondition for "
            f"{test_case.get('id', '<unknown>')}: valid credentials are absent "
            "from the JSON suite."
        )
    driver.find_element(*TARGETS["username"]).send_keys(username)
    driver.find_element(*TARGETS["password"]).send_keys(password)
    driver.find_element(*TARGETS["login_button"]).click()
    _wait(driver).until(EC.url_contains("inventory.html"))

    if requires_logout_setup:
        _open_menu(driver)
        _click_target(driver, "logout")
        _wait(driver).until(
            lambda active_driver: "inventory.html" not in active_driver.current_url
        )
        return

    products = []
    for value in test_case.get("test_data", {}).values():
        if isinstance(value, str) and value.startswith("Sauce Labs "):
            products.append(value)
    for value in re.findall(r"Sauce Labs [A-Za-z0-9 -]+", test_case.get("preconditions", "")):
        if value not in products:
            products.append(value.strip().rstrip(".,'"))

    needs_cart = any(term in preconditions for term in (
        "cart contains",
        "shopping cart contains",
        "cart has items",
        "at least one product",
        "with products in cart",
        "is in the cart",
        "are in the cart",
        "already in the cart",
        "in the shopping cart",
    ))
    if "modified the application's shopping state" in preconditions and not products:
        raise UnsupportedAutomationError(
            f"Cannot establish the modified shopping-state precondition for "
            f"{test_case.get('id', '<unknown>')}: no product is specified."
        )
    if needs_cart and products:
        _add_products(driver, products)
    elif needs_cart and not products:
        raise UnsupportedAutomationError(
            f"Cannot establish the cart-content precondition for "
            f"{test_case.get('id', '<unknown>')}: no product is specified in its "
            "test data or preconditions."
        )

    if ("product details page" in preconditions
            or "viewing the product details" in preconditions):
        if not products:
            raise UnsupportedAutomationError(
                f"Cannot establish the product-details precondition for "
                f"{test_case.get('id', '<unknown>')}: no product is specified."
            )
        _click_product(driver, products[0])

    if ("checkout information page" in preconditions
            or "checkout overview" in preconditions
            or "overview page" in preconditions):
        if "overview" in preconditions and (
            "subtotal" in preconditions or "products in cart" in preconditions
            or "cart contains" in preconditions
        ) and not products:
            raise UnsupportedAutomationError(
                f"Cannot establish the checkout-overview precondition for "
                f"{test_case.get('id', '<unknown>')}: the required cart product "
                "is not specified in test data or preconditions."
            )
        _click_target(driver, "cart_link")
        _wait(driver).until(EC.url_contains("cart.html"))
        _click_target(driver, "checkout")
        _wait(driver).until(EC.url_contains("checkout-step-one.html"))
        if "overview" in preconditions:
            checkout_data = next(
                (case.get("test_data", {}) for case in all_cases
                 if case.get("id") == "TC-US-05-002"),
                {},
            )
            required_fields = ("first_name", "last_name", "postal_code")
            if not all(checkout_data.get(field) for field in required_fields):
                raise UnsupportedAutomationError(
                    f"Cannot establish checkout information for "
                    f"{test_case.get('id', '<unknown>')}: valid checkout data is "
                    "absent from the JSON suite."
                )
            for field, locator_name in (
                ("first_name", "first_name"),
                ("last_name", "last_name"),
                ("postal_code", "postal_code"),
            ):
                driver.find_element(*TARGETS[locator_name]).send_keys(
                    str(checkout_data[field])
                )
            _click_target(driver, "checkout_continue")
            _wait(driver).until(EC.url_contains("checkout-step-two.html"))