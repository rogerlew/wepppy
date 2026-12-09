"""Capture exported fixture responses in Chromium and assert layout and anchor behavior."""
import argparse
import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def capture(inputs, output, names):
    static = Path(__file__).resolve().parents[4] / "wepppy/weppcloud/static"
    output.mkdir(parents=True, exist_ok=True)
    geometry = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_EXECUTABLE") or None)
        for name in names:
            is_email = name in {"accepted", "added", "removed", "reference"}
            source = inputs / (("acceptance/" if name in {"accepted", "added", "removed", "inbox"} else "") + name + ".html")
            for width in ([980, 390, 320] if is_email else [1366, 390, 320]):
                page = browser.new_page(viewport={"width": width, "height": 900}, device_scale_factor=1)
                def respond(route):
                    path = urlsplit(route.request.url).path
                    if path == "/preview":
                        route.fulfill(content_type="text/html", body=source.read_bytes())
                    elif "/static/" in path:
                        file = static / path.split("/static/", 1)[1]
                        route.fulfill(path=file, content_type=mimetypes.guess_type(file)[0] or "application/octet-stream")
                    elif path.endswith("/unread-count"):
                        unread = len(page.locator("[data-notification-id]").all()) if name == "inbox" else 0
                        route.fulfill(json={"Content": {"unread_count": unread}})
                    else:
                        route.abort()
                page.route("**/*", respond)
                page.goto("http://fixture.example.test/preview", wait_until="networkidle")
                page.evaluate("document.fonts.ready")
                assert page.locator("h1").count() == 1, name
                scroll_width = page.evaluate("document.documentElement.scrollWidth")
                if scroll_width != width:
                    outside = page.evaluate("""() => [...document.querySelectorAll('body *')].filter(
                        e => e.getBoundingClientRect().right > innerWidth + 1).map(e => [e.tagName,
                        e.className.toString(), Math.round(e.getBoundingClientRect().width)])""")
                    raise AssertionError((name, width, scroll_width, outside))
                key = f"{name}-{width}"
                observed = geometry[key] = {"width": width, "scroll_width": scroll_width}
                if name.startswith("profile"):
                    nav = page.get_by_role("navigation", name="On this page")
                    first_card = page.locator("section.wc-card").first
                    links = nav.get_by_role("link")
                    sections = [link.get_attribute("href") for link in links.all()]
                    assert len(sections) == (6 if name == "profile" else 5), sections
                    for link, href in zip(links.all(), sections):
                        heading = page.locator(href)
                        assert heading.is_visible() and heading.inner_text() == link.inner_text(), href
                    nav_rect, card_rect = nav.bounding_box(), first_card.bounding_box()
                    if width > 800:
                        assert nav_rect["x"] >= card_rect["x"] + card_rect["width"]
                    else:
                        assert nav_rect["y"] + nav_rect["height"] <= card_rect["y"]
                    observed.update(nav=nav_rect, first_card=card_rect, sections=sections)
                    if name == "profile" and width != 320:
                        page.screenshot(path=output / f"{key}.png", full_page=True)
                        if width == 1366:
                            page.screenshot(path=output / "profile-overview.png")
                    jump = nav.get_by_role("link", name="Notifications", exact=True)
                    jump.focus()
                    jump.press("Enter")
                    assert page.evaluate("document.activeElement.id") == "notifications-heading"
                    if width > 800:
                        observed["anchored_sidebar_top"] = nav.bounding_box()["y"]
                        assert 0 <= observed["anchored_sidebar_top"] <= 48
                    if name == "profile" and width == 390:
                        page.locator('section[aria-labelledby="notifications-heading"]').screenshot(
                            path=output / "profile-notifications-390.png")
                elif is_email:
                    table = page.locator("table[bgcolor='#ffffff']")
                    observed.update(card=table.bounding_box(), title=page.locator("h1").inner_text())
                    assert observed["card"]["width"] == min(600, width - 24), (name, observed)
                    if width != 320:
                        page.locator("body > table").screenshot(path=output / f"{key}.png")
                elif width != 320:
                    if name == "admin":
                        page.locator("#user_id").select_option(label="avery@example.test (1)")
                        page.locator("#group_key").select_option(value="palouse-agriculture")
                        field = page.locator("#reason")
                        field.fill("Access approved for the Palouse research collaboration.")
                        form = field.locator("xpath=ancestor::section[1]")
                        form.screenshot(path=output / f"{key}.png")
                    else:
                        assert page.locator("[data-notification-id]").count() >= 3
                        page.screenshot(path=output / f"{key}.png", full_page=True)
                page.close()
        browser.close()
    manifest = output.parent / "layout-measurements.json"
    existing = json.loads(manifest.read_text()) if manifest.exists() else {}
    manifest.write_text(json.dumps(existing | geometry, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("names", nargs="+", choices=[
        "profile", "profile-basic", "admin", "reference", "accepted", "added", "removed", "inbox"])
    args = parser.parse_args()
    capture(args.inputs, args.output, args.names)
