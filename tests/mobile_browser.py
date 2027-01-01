"""Optional offline browser regression for the phone portfolio layout.

Run: CHROME=/path/to/chromium python tests/mobile_browser.py
No network requests, account data or external navigation.
"""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PHONE_WIDTHS = (320, 360, 390, 414, 620)


def box(locator):
    value = locator.bounding_box()
    assert value is not None
    return value


def measure(page, width):
    page.set_viewport_size({"width": width, "height": 844})
    page.goto((ROOT / "index.html").as_uri())
    assert page.locator("h1").inner_text().replace("\n", " ") == "Ayush Sharma."
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
    if width <= 620:
        # Guard against returning to the full-width, separate portrait or the
        # earlier absolute thumbnail that could overlap a card description.
        assert page.locator(".hero-copy").evaluate("(el) => getComputedStyle(el).display") == "contents"
        name = box(page.locator(".hero h1"))
        portrait = box(page.locator(".profile"))
        intro = box(page.locator(".hero .lede"))
        assert portrait["x"] >= name["x"] + name["width"] - 1, width
        assert intro["y"] >= portrait["y"] + portrait["height"] - 1, width
        for link in page.locator(".hero .button-row a").all():
            bounds = box(link)
            assert bounds["height"] >= 44 and bounds["x"] >= -1 and bounds["x"] + bounds["width"] <= width + 1
        for card in page.locator(".project:has(.project-art)").all():
            art = box(card.locator(".project-art"))
            body = box(card.locator(".project-body"))
            assert art["x"] >= body["x"] + body["width"] - 1, width
            assert art["height"] <= 60, width
        for link in page.locator(".project-body .text-link").all():
            assert box(link)["height"] >= 44, width
    else:
        # Desktop must retain the full-width illustrated project cards.
        assert page.locator(".hero-copy").evaluate("(el) => getComputedStyle(el).display") != "contents"
        assert page.locator(".project").first.evaluate("(el) => getComputedStyle(el).flexDirection") == "column"

    page.locator('[data-filter="web"]').click()
    card = page.locator(".project").filter(has=page.get_by_role("heading", name="CUNNACT", exact=True))
    assert card.count() == 1 and card.is_visible()
    assert set(page.locator(".project:visible h3").all_inner_texts()) == {
        "PS Construction", "CUNNACT", "RailSplit", "Restaurant Website", "HackWithAS Portfolio"
    }
    rail = page.locator(".project").filter(has=page.get_by_role("heading", name="RailSplit", exact=True))
    assert rail.count() == 1 and rail.is_visible()
    assert rail.get_by_role("link").get_attribute("href") == "https://railsplit-hackwithas.coyporpoise128.chatgpt.site"
    assert page.locator('[data-filter="software"]').inner_text() == 'Software'
    for category, expected in (
        ("ai", {"31AI", "Rain Prediction Model", "AI Research Travel Agent"}),
        ("analytics", {"RetailPulse", "Credit Card Fraud Risk Analysis"}),
        ("iot", {"Smart Street Light"}),
        ("security", {"SentinelLog Lab", "SENTRIX AI"}),
        ("software", {"Employee Payroll Management System", "PSC Biller"}),
    ):
        page.locator(f'[data-filter="{category}"]').click()
        assert set(page.locator(".project:visible h3").all_inner_texts()) == expected
    page.locator('[data-filter="all"]').click()
    assert page.locator(".project:visible").count() == 15


if __name__ == "__main__":
    chrome = os.environ.get("CHROME")
    if not chrome:
        raise SystemExit("Set CHROME to a locally installed Chromium browser.")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome)
        context = browser.new_context()
        context.route("https://**", lambda route: route.abort())
        context.route("http://**", lambda route: route.abort())
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        for width in (*PHONE_WIDTHS, 1024):
            measure(page, width)
        assert not errors, errors
        browser.close()
    print("PASS: 320/360/390/414/620/1024px layout and actual web filter")
