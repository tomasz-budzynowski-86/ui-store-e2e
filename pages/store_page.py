"""Store catalogue: category navigation and adding in-stock devices to the cart."""

import logging
from decimal import Decimal
from typing import NamedTuple

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC

from pages.base_page import BASE_URL, BasePage
from utils import parse_price

log = logging.getLogger(__name__)


class Product(NamedTuple):
    name: str
    price: Decimal  # VAT and surcharge included


class StorePage(BasePage):
    # In stock (enabled "Add to Cart") and with the VAT-inclusive price already rendered.
    # "Select" (variant) and "Notify me" (sold out) cards do not match.
    AVAILABLE_CARDS = (
        By.XPATH,
        "//a[contains(@href, '/products/')]"
        "[.//button[normalize-space()='Add to Cart' and not(@disabled)]]"
        "[.//div[not(*) and contains(., 'incl.')]]",
    )  # TODO: verify locator on live DOM
    CARD_IMAGE = (By.CSS_SELECTOR, "picture img")  # alt = product name  
    CARD_PRICE = (By.XPATH, ".//div[not(*) and contains(., 'incl.')]")  # TODO: verify locator on live DOM
    HEADER_CART_BADGE = (By.CSS_SELECTOR, "#header-sticky-wrap [data-test-id='cart-quantity']")  # TODO: verify locator on live DOM
    # The bottom bar is only rendered once the cart has something in it.
    FOOTER_CART_BADGE = (By.CSS_SELECTOR, "#cart-summary [data-test-id='cart-quantity']")  # TODO: verify locator on live DOM

    # Locators with a parameter.
    @staticmethod
    def category_link(slug: str) -> tuple[str, str]:
        return By.CSS_SELECTOR, f"a[href$='/category/{slug}']"  # TODO: verify locator on live DOM

    @staticmethod
    def active_category(slug: str) -> tuple[str, str]:
        return By.CSS_SELECTOR, f"a[data-test-id='inline-category-selected'][href$='/category/{slug}']"  # TODO: verify locator on live DOM

    @staticmethod
    def card_add_button(href: str) -> tuple[str, str]:
        return By.XPATH, f"//a[@href='{href}']//button[normalize-space()='Add to Cart']"  # TODO: verify locator on live DOM

    def open_store(self) -> None:
        self.open(BASE_URL)
        self.dismiss_popups()

    def open_category(self, slug: str) -> None:
        log.info("Opening category '%s'", slug)
        self.safe_click(self.category_link(slug))
        self.wait().until(
            EC.presence_of_element_located(self.active_category(slug)),
            message=f"Category '{slug}' did not open",
        )

    def add_available_products(self, quantity: int, name_prefix: str = "") -> list[Product]:
        """Add up to ``quantity`` different in-stock products and return them."""
        cards = self.wait().until(
            EC.presence_of_all_elements_located(self.AVAILABLE_CARDS),
            message="No in-stock products with a VAT-inclusive price found",
        )
        # Read everything before clicking, so a re-render cannot make the cards stale.
        candidates = []
        for card in cards:
            name = card.find_element(*self.CARD_IMAGE).get_attribute("alt")
            if name.startswith(name_prefix):
                price_text = card.find_element(*self.CARD_PRICE).get_attribute("textContent")
                candidates.append((Product(name, parse_price(price_text)), card.get_dom_attribute("href")))

        added: list[Product] = []
        for product, href in candidates:
            if len(added) == quantity:
                break
            if any(product.name == other.name for other in added):
                continue
            self._add_to_cart(href)
            added.append(product)
            log.info("Added '%s' (%s EUR)", product.name, product.price)
        return added

    def _badge_count(self, locator: tuple[str, str]) -> int:
        badges = self.driver.find_elements(*locator)
        return int(badges[0].get_attribute("textContent") or 0) if badges else 0

    def _add_to_cart(self, href: str) -> None:
        expected_count = self._badge_count(self.HEADER_CART_BADGE) + 1
        self.safe_click(self.card_add_button(href))
        for place, locator in (("Header", self.HEADER_CART_BADGE), ("Footer", self.FOOTER_CART_BADGE)):
            self.wait().until(
                lambda _: self._badge_count(locator) == expected_count,
                message=f"{place} cart badge did not reach {expected_count} after adding {href}",
            )
        log.info("Header and footer cart badges show %d", expected_count)
