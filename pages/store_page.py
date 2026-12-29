import logging
from decimal import Decimal
from typing import NamedTuple

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC

from pages.base_page import BASE_URL, BasePage
from utils import parse_price, product_slug

log = logging.getLogger(__name__)


class Product(NamedTuple):
    slug: str
    name: str
    price: Decimal


class StorePage(BasePage):
    CARD_IMAGE = (By.CSS_SELECTOR, "picture img")

    PRODUCT_FOOTER = (By.ID, "variant-sticky-footer")
    PRODUCT_TITLE = (By.XPATH, "//div[@id='variant-sticky-footer']/../div[1]/descendant::div[not(*)][1]")
    PRODUCT_PRICE = (By.XPATH, "//div[@id='variant-sticky-footer']//div[not(*) and contains(., 'incl.')]")
    PRODUCT_ADD_BUTTON = (By.CSS_SELECTOR, "#variant-sticky-footer button[label='Add to Cart']:not([disabled])")
    PRODUCT_SOLD_OUT_BUTTON = (By.XPATH, "//div[@id='variant-sticky-footer']//button[contains(., 'Notif')]")

    HEADER_CART_BADGE = (By.CSS_SELECTOR, "#header-sticky-wrap [data-test-id='cart-quantity']")
    FOOTER_CART_BADGE = (By.CSS_SELECTOR, "#cart-summary [data-test-id='cart-quantity']")

    @staticmethod
    def category_link(slug: str) -> tuple[str, str]:
        return By.CSS_SELECTOR, f"a[href$='/category/{slug}']"

    @staticmethod
    def active_category(slug: str) -> tuple[str, str]:
        return By.CSS_SELECTOR, f"a[data-test-id='inline-category-selected'][href$='/category/{slug}']"

    @staticmethod
    def card_image_link(href: str) -> tuple[str, str]:
        return By.CSS_SELECTOR, f"a[href='{href}'] picture"

    @staticmethod
    def in_stock_cards(category_slug: str) -> tuple[str, str]:
        family = category_slug.removeprefix("all-")
        return By.CSS_SELECTOR, (
            f"a[href*='/category/{family}'][href*='/products/']:has("
            "button[label='Add to Cart']:not([disabled]), button[label='Select']:not([disabled]))"
        )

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

    def add_available_products(self, category_slug: str, quantity: int, name_prefix: str = "") -> list[Product]:
        added: list[Product] = []
        for href in self._in_stock_links(category_slug, name_prefix):
            if len(added) == quantity:
                break
            self._open_product(href)
            if self._can_add_to_cart():
                product = self._read_product(href)
                self._add_to_cart()
                added.append(product)
                log.info("Added '%s' (%s EUR)", product.name, product.price)
            else:
                log.info("Skipped, cannot be added to the cart: %s", href)
            self._back_to_category()
        return added

    def _in_stock_links(self, category_slug: str, name_prefix: str) -> list[str]:
        cards = self.wait().until(
            EC.presence_of_all_elements_located(self.in_stock_cards(category_slug)),
            message=f"No in-stock products found in '{category_slug}'",
        )
        hrefs = [card.get_dom_attribute("href") for card in cards if self._card_name(card).startswith(name_prefix)]
        return list(dict.fromkeys(hrefs))

    def _card_name(self, card: WebElement) -> str:
        return card.find_element(*self.CARD_IMAGE).get_attribute("alt")

    def _open_product(self, href: str) -> None:
        self.safe_click(self.card_image_link(href))
        self.wait().until(
            EC.any_of(
                EC.visibility_of_element_located(self.PRODUCT_PRICE),
                EC.visibility_of_element_located(self.PRODUCT_SOLD_OUT_BUTTON),
            ),
            message=f"Product page did not load: {href}",
        )

    def _can_add_to_cart(self) -> bool:
        return bool(self.driver.find_elements(*self.PRODUCT_ADD_BUTTON))

    def _read_product(self, href: str) -> Product:
        name = self.driver.find_element(*self.PRODUCT_TITLE).text
        price = parse_price(self.driver.find_element(*self.PRODUCT_PRICE).text)
        return Product(product_slug(href), name, price)

    def _add_to_cart(self) -> None:
        expected_count = self._badge_count(self.HEADER_CART_BADGE) + 1
        self.safe_click(self.PRODUCT_ADD_BUTTON)
        self._wait_for_badge(self.HEADER_CART_BADGE, expected_count, "Header")
        self._wait_for_badge(self.FOOTER_CART_BADGE, expected_count, "Footer")
        log.info("Header and footer cart badges show %d", expected_count)

    def _badge_count(self, locator: tuple[str, str]) -> int:
        badges = self.driver.find_elements(*locator)
        return int(badges[0].get_attribute("textContent") or 0) if badges else 0

    def _wait_for_badge(self, locator: tuple[str, str], expected_count: int, place: str) -> None:
        self.wait().until(
            lambda _: self._badge_count(locator) == expected_count,
            message=f"{place} cart badge did not reach {expected_count}",
        )

    def _back_to_category(self) -> None:
        self.driver.back()
        self.wait().until(
            EC.invisibility_of_element_located(self.PRODUCT_FOOTER), message="Did not return to the category page"
        )
