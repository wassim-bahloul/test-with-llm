import re


class UnsupportedAutomationError(NotImplementedError):
    """Raised when a test case cannot be translated or verified safely."""


def _quoted_values(text):
    return re.findall(r"""['"]([^'"]+)['"]""", text)


def _product_values(text, test_data):
    quoted = [
        value for value in _quoted_values(text)
        if value.lower().startswith("sauce labs ")
    ]
    if quoted:
        return quoted

    return [
        str(value) for key, value in test_data.items()
        if (key == "product" or key.startswith("product_")
            or key in ("sample_product", "expected_name"))
        and isinstance(value, str)
        and value.lower().startswith("sauce labs ")
    ]


def _field_target(text):
    normalized = text.lower()
    if "username" in normalized:
        return "username"
    if "password" in normalized:
        return "password"
    if "first name" in normalized:
        return "first_name"
    if "last name" in normalized:
        return "last_name"
    if "postal code" in normalized or "zipcode" in normalized:
        return "postal_code"
    return None


def _is_button_locate_only(text):
    return (
        "button" in text
        and re.search(r"\b(locate|identify|find)\b", text)
        and not re.search(r"\bclick\b", text)
    )


def _sort_option(text, test_data):
    for value in _quoted_values(text):
        if value.lower() in {
            "name (a to z)", "name (z to a)",
            "price (low to high)", "price (high to low)",
        }:
            return value

    for key in ("sorting_option", "new_option", "second_option",
                "first_option", "initial_option"):
        value = test_data.get(key)
        if isinstance(value, str) and value.lower() in {
            "name (a to z)", "name (z to a)",
            "price (low to high)", "price (high to low)",
        }:
            if key in text.lower() or len(test_data) == 1:
                return value

    normalized = text.lower()
    if "price" in normalized and ("descending" in normalized or "high to low" in normalized):
        return "Price (high to low)"
    if "price" in normalized and ("ascending" in normalized or "low to high" in normalized):
        return "Price (low to high)"
    if "alphabetically" in normalized and ("reverse" in normalized or "z to a" in normalized):
        return "Name (Z to A)"
    if "alphabetically" in normalized or "a to z" in normalized:
        return "Name (A to Z)"
    return None


def translate_step(step, test_data=None):
    test_data = test_data or {}
    text = step.lower().strip()

    if "leave" in text and "empty" in text:
        target = _field_target(text)
        if target:
            return {"action": "clear", "target": target}

    if "enter" in text and _field_target(text):
        target = _field_target(text)
        return {"action": "type", "target": target}

    if "click" in text and "login" in text:
        return {"action": "click", "target": "login_button"}
    if "open" in text and "login" in text:
        return {"action": "navigate", "target": "login_page"}

    if "browser's back" in text or "browser back" in text:
        return {"action": "browser_back"}
    if "refresh" in text:
        return {"action": "refresh"}

    if "reset app state" in text:
        return {"action": "click", "target": "reset_app_state"}
    if "logout" in text or "log out" in text:
        return {"action": "click", "target": "logout"}
    if "navigation menu" in text or "menu icon" in text:
        if "locate" in text and "click" not in text:
            return {"action": "locate_menu_button"}
        if "click" in text or "open" in text:
            return {"action": "open_menu"}
    if _is_button_locate_only(text):
        return {"action": "noop"}
    if "all items" in text or "products link" in text:
        return {"action": "click", "target": "all_items"}

    
    if "continue shopping" in text:
        return {"action": "click", "target": "continue_shopping"}

# Specific checkout buttons must be checked before generic checkout.
    if "finish button" in text or "click the finish" in text:
        return {"action": "click", "target": "finish"}

    if "cancel button" in text or "click the cancel" in text:
        return {"action": "click", "target": "cancel"}

    if "continue button" in text:
        return {"action": "click", "target": "checkout_continue"}

    if "checkout" in text and ("click" in text or "select" in text):
        if "continue" in text:
            return {"action": "click", "target": "checkout_continue"}
        return {"action": "click", "target": "checkout"}


    if "sorting" in text or "sort option" in text or "sorted" in text:
        option = _sort_option(text, test_data)
        if option:
            action = "select_sort_and_assert" if (
                "select" in text and ("verify" in text or "sorted" in text)
            ) else "select_sort"
            return {"action": action, "value": option}
        if "verify" in text or "sorted" in text:
            return {"action": "assert_sort", "value": None}

    count_match = re.search(r"\bcount\b.*?\b(\d+)\b", text)
    if "cart" in text and count_match:
        return {"action": "assert_cart_count", "count": int(count_match.group(1))}
    if "observe" in text and "cart icon" in text:
        return {"action": "inspect_cart_badge"}
    if "observe" in text and ("cart count" in text or "cart badge" in text):
        return {"action": "inspect_cart_badge"}

    products = _product_values(step, test_data)
    if "product details displayed in the list" in text:
        return {"action": "inspect_cart"}
    if "list of displayed products" in text or "unit price" in text:
        return {"action": "inspect_overview"}
    if "add" in text and "cart" in text:
        if products:
            return {"action": "add_products", "products": products}
    if "remove" in text and ("cart" in text or products):
        if products:
            return {"action": "remove_products", "products": products}

    if "cart" in text and ("navigate" in text
                           or "open" in text or "page" in text):
        return {"action": "open_cart"}

    if "products page" in text or "product catalog" in text:
        if "navigate" in text or "direct" in text or "attempt" in text:
            return {"action": "navigate", "target": "inventory_page"}
        if "observe" in text or "inspect" in text:
            return {"action": "inspect_catalog"}

    if "sorting" in text and "verify" in text:
        return {"action": "assert_sort", "value": _sort_option(text, test_data)}

    if "product" in text and products:
        if "back to products" in text:
            return {"action": "click", "target": "back_to_products"}
        if "details page" in text and (
            "inspect" in text or "observe" in text or "verify" in text
        ):
            return {"action": "verify_product_details", "product": products[0]}
        if "locate" in text and "click" not in text:
            return {"action": "locate_product", "product": products[0]}
        if "click" in text or "select" in text or "locate" in text:
            return {"action": "open_product", "product": products[0]}
        if "note" in text or "inspect" in text or "observe" in text:
            return {"action": "capture_product", "product": products[0]}
        if "verify" in text or "check" in text:
            return {"action": "verify_product_details", "product": products[0]}

    if "back to products" in text:
        return {"action": "click", "target": "back_to_products"}

    if "checkout overview" in text or "overview page" in text:
        if "navigate" in text:
            return {"action": "ensure_overview"}
        return {"action": "inspect_overview"}
    if "summary section" in text or "subtotal" in text:
        return {"action": "inspect_overview"}
    if "tax" in text or "total amount" in text or "unit price" in text:
        return {"action": "inspect_overview"}

    if "confirmation page" in text or "confirmation message" in text:
        return {"action": "inspect_confirmation"}
    if "shopping cart status" in text or "cart status" in text:
        return {"action": "open_cart"}

    if "checkout information page" in text:
        return {"action": "inspect_checkout"}
    if "shopping cart" in text and ("navigate" in text or "open" in text):
        return {"action": "open_cart"}

    if "product details url" in text and "without logging in" in text:
        raise UnsupportedAutomationError(
            "The JSON target URL does not match SauceDemo's inventory-item route."
        )

    if "direct url" in text or "directly to the url" in text:
        if "inventory" in text or "protected page" in text:
            return {"action": "navigate", "target": "inventory_page"}
        if "product details" in text:
            target_url = test_data.get("target_url")
            if target_url and "product-details" in target_url.lower():
                raise UnsupportedAutomationError(
                    "The JSON product-details URL does not match SauceDemo's "
                    "inventory-item route."
                )
            return {
                "action": "navigate",
                "target": "product_details_url",
                "value": target_url,
            }

    if "navigate to product details page url" in text:
        raise UnsupportedAutomationError(
            "The JSON does not define the behavior or route for an invalid product ID."
        )

    if "press enter" in text:
        return {"action": "noop"}

    if "observe" in text or "inspect" in text or "verify" in text:
        if "cart" in text:
            return {"action": "inspect_cart"}
        if "product" in text and "catalog" in text:
            return {"action": "inspect_catalog"}
        if "menu" in text:
            return {"action": "inspect_menu"}

    raise UnsupportedAutomationError(f"Unsupported test step: {step}")


def translate_test_case(test_case):
    test_id = test_case.get("id", "<unknown>")
    steps = test_case.get("steps", [])
    if not isinstance(steps, list):
        raise UnsupportedAutomationError(
            f"Unsupported steps format for {test_id}: expected a list."
        )

    return {
        "test_id": test_id,
        "actions": [
            translate_step(step, test_case.get("test_data", {}))
            for step in steps
        ],
    }
