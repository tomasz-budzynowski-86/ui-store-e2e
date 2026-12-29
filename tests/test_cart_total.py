"""E2E: the cart holds the selected devices and its total equals the sum of their prices."""

from decimal import Decimal

from pages.cart_page import CartPage
from pages.store_page import Product, StorePage

# (category, URL slug, quantity, product-name prefix)
DEVICES_TO_BUY = [
    ("UniFi Cloud Gateway", "all-cloud-gateways", 2, ""),
    ("Switching", "all-switching", 1, ""),
    ("WiFi", "all-wifi", 1, ""),
    ("Camera Security", "all-physical-security", 2, "Camera "),
]


def test_cart_total_matches_selected_devices(driver, record_property):
    store = StorePage(driver)
    store.open_store()

    selected: list[Product] = []
    for category, slug, quantity, name_prefix in DEVICES_TO_BUY:
        store.open_category(slug)
        added = store.add_available_products(quantity, name_prefix)
        assert len(added) == quantity, f"{category}: needed {quantity} in-stock devices, found {len(added)}"
        selected.extend(added)

    cart = CartPage(driver)
    cart.open_cart()
    record_property("cart_screenshot", str(cart.screenshot_total()))
    cart_names = sorted(cart.item_names())
    table_total = cart.table_total()
    order_details_total = cart.order_details_total()

    selected_names = sorted(product.name for product in selected)
    assert cart_names == selected_names, (
        f"Cart items do not match the selected devices:\nSelected: {selected_names}\nIn cart:  {cart_names}"
    )

    expected = sum((product.price for product in selected), Decimal())
    items = "\n".join(f"  - {product.name}: {product.price} EUR" for product in selected)
    summary = (
        f"{items}\nExpected sum: {expected} EUR\n"
        f"Cart table total: {table_total} EUR\nOrder Details total: {order_details_total} EUR"
    )
    assert table_total == expected, f"Cart table total does not match the selected devices:\n{summary}"
    assert order_details_total == expected, f"Order Details total does not match the selected devices:\n{summary}"
