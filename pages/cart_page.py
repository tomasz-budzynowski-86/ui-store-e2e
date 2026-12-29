"""Cart ("Shopping Cart") page."""

import logging
from decimal import Decimal
from pathlib import Path

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from pages.base_page import BASE_URL, BasePage
from utils import parse_price

log = logging.getLogger(__name__)


class CartPage(BasePage):
    URL = f"{BASE_URL}/checkout"  # the store redirects /cart here

    TABLE_TOTAL = (By.XPATH, "//div[normalize-space()='Total:']/following::div[1]")
    ORDER_DETAILS_TOTAL = (By.XPATH, "//div[normalize-space()='Total']/following-sibling::div[1]")
    # Product rows only: surcharge rows have no product link.
    ITEM_NAMES = (By.XPATH, "//div[@title]/a[contains(@href, '/products/')]")
    
    def open_cart(self) -> None:
        self.open(self.URL)
        self.wait().until(EC.visibility_of_element_located(self.TABLE_TOTAL), message="Cart total not shown")

    def item_names(self) -> list[str]:
        """Return the product names in the cart, without the " / <variant>" suffix."""
        links = self.wait().until(
            EC.visibility_of_all_elements_located(self.ITEM_NAMES), message="No products shown in the cart"
        )
        names = [link.text.split(" / ")[0] for link in links]
        log.info("Cart items: %s", ", ".join(names))
        return names

    def table_total(self) -> Decimal:
        return self._read_total(self.TABLE_TOTAL, "Cart table")

    def order_details_total(self) -> Decimal:
        return self._read_total(self.ORDER_DETAILS_TOTAL, "Order Details")

    def screenshot_total(self) -> Path:
        self.scroll_into_view(self.wait().until(EC.visibility_of_element_located(self.TABLE_TOTAL)))
        return self.save_screenshot("cart_total")

    def _read_total(self, locator: tuple[str, str], source: str) -> Decimal:
        element = self.wait().until(EC.visibility_of_element_located(locator), message=f"{source} total not shown")
        total = parse_price(element.text)
        log.info("%s total: %s EUR", source, total)
        return total
