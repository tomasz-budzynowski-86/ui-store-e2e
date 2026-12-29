"""Shared browser actions. All synchronisation is done with explicit waits."""

import logging
from pathlib import Path

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

log = logging.getLogger(__name__)

BASE_URL = "https://eu.store.ui.com/eu/en"
SCREENSHOT_DIR = Path(__file__).resolve().parents[1] / "reports" / "screenshots"


class BasePage:
    TIMEOUT = 20
    POPUP_TIMEOUT = 10

    COOKIE_ACCEPT = (By.ID, "onetrust-accept-btn-handler")  
    COOKIE_BANNER = (By.ID, "onetrust-banner-sdk") 
    REGION_CONTINUE = (By.XPATH, "//button[normalize-space()='Continue to Europe Store']")  # TODO: verify locator on live DOM

    def __init__(self, driver: WebDriver):
        self.driver = driver

    def wait(self, timeout: float | None = None) -> WebDriverWait:
        return WebDriverWait(
            self.driver,
            timeout or self.TIMEOUT,
            ignored_exceptions=(StaleElementReferenceException,),
        )

    def open(self, url: str) -> None:
        log.info("Opening %s", url)
        self.driver.get(url)

    def scroll_into_view(self, element: WebElement) -> None:
        # Centring keeps the element clear of the sticky header and bottom bar.
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)

    def safe_click(self, locator: tuple[str, str], timeout: float | None = None) -> None:
        """Click the first visible match, retrying while it is covered or re-rendering."""

        def attempt(driver: WebDriver) -> bool:
            visible = EC.visibility_of_any_elements_located(locator)(driver)
            if not visible or not EC.element_to_be_clickable(visible[0])(driver):
                return False
            self.scroll_into_view(visible[0])
            try:
                visible[0].click()
            except ElementClickInterceptedException:
                return False
            return True

        self.wait(timeout).until(attempt, message=f"Could not click {locator}")

    def dismiss_popups(self) -> None:
        """Accept the cookie banner and close the region popup, if either appears."""
        for name, locator in (("cookie banner", self.COOKIE_ACCEPT), ("region popup", self.REGION_CONTINUE)):
            try:
                self.safe_click(locator, timeout=self.POPUP_TIMEOUT)
                log.info("Dismissed %s", name)
            except TimeoutException:
                log.info("No %s shown", name)
        self.wait().until(EC.invisibility_of_element_located(self.COOKIE_BANNER))

    def save_screenshot(self, name: str) -> Path:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        path = SCREENSHOT_DIR / f"{name}.png"
        if not self.driver.save_screenshot(str(path)):
            raise OSError(f"Could not save screenshot to {path}")
        log.info("Screenshot saved: %s", path)
        return path
