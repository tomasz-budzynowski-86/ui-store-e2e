import logging
from decimal import Decimal
from pathlib import Path

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from pages.base_page import BASE_URL, BasePage
from utils import parse_price, product_slug

log = logging.getLogger(__name__)


class CartPage(BasePage):
    URL = f"{BASE_URL}/checkout"

    TABLE_TOTAL = (By.XPATH, "//div[normalize-space()='Total:']/following::div[1]")
    ORDER_DETAILS_TOTAL = (By.XPATH, "//div[normalize-space()='Total']/following-sibling::div[1]")
    ITEM_LINKS = (By.XPATH, "//div[@title]/a[contains(@href, '/products/')]")

    def open_cart(self) -> None:
        self.open(self.URL)
        self.wait().until(EC.visibility_of_element_located(self.TABLE_TOTAL), message="Cart total not shown")

    def item_slugs(self) -> list[str]:
        links = self.wait().until(
            EC.visibility_of_all_elements_located(self.ITEM_LINKS), message="No products shown in the cart"
        )
        log.info("Cart items: %s", ", ".join(link.text for link in links))
        return [product_slug(link.get_dom_attribute("href")) for link in links]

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
