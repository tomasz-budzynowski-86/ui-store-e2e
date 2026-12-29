"""CLI options, the WebDriver fixture and HTML report attachments."""

import base64
from pathlib import Path

import pytest
from pytest_html import extras as html_extras
from selenium import webdriver

# Selenium Manager (built into Selenium) resolves the driver binaries.
BROWSERS = {
    "chrome": (webdriver.Chrome, webdriver.ChromeOptions, "--headless=new"),
    "edge": (webdriver.Edge, webdriver.EdgeOptions, "--headless=new"),
    "firefox": (webdriver.Firefox, webdriver.FirefoxOptions, "-headless"),
}


def pytest_addoption(parser):
    parser.addoption("--browser", choices=tuple(BROWSERS), default="chrome", help="Browser to run in")
    parser.addoption("--headless", action="store_true", help="Run without a browser window")


@pytest.fixture
def driver(request):
    driver_class, options_class, headless_flag = BROWSERS[request.config.getoption("--browser")]
    options = options_class()
    if request.config.getoption("--headless"):
        options.add_argument(headless_flag)
    browser = driver_class(options=options)
    browser.set_window_size(1920, 1080)
    yield browser
    browser.quit()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    report = (yield).get_result()
    if report.when != "call":
        return

    attachments = getattr(report, "extras", [])

    # The test registers its cart screenshot with record_property.
    cart_screenshot = dict(item.user_properties).get("cart_screenshot")
    if cart_screenshot:
        image = Path(cart_screenshot).read_bytes()
        attachments.append(html_extras.png(base64.b64encode(image).decode("ascii"), name="Cart total"))

    browser = item.funcargs.get("driver")
    if report.failed and browser:
        attachments.append(html_extras.url(browser.current_url, name="URL at failure"))
        attachments.append(html_extras.png(browser.get_screenshot_as_base64(), name="Failure"))

    report.extras = attachments
