"""Browser checks with a synthetic buffered stream. Run against the local frontend."""

import json
import os

from playwright.sync_api import sync_playwright


def run(browser, width):
    page = browser.new_page(viewport={"width": width, "height": 850})
    page.set_default_timeout(10000)
    errors = []
    page.on("pageerror", lambda err: errors.append(str(err)))

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    page.route(
        "**/api/health",
        lambda route: route.fulfill(
            json={"status": "ok", "ai": True, "history": False, "vectors": False}
        ),
    )
    answer = "\n\n".join(f"**Step {i}** Read this example." for i in range(1, 45))
    body = (
        "\n".join(
            json.dumps(row)
            for row in [{"delta": answer}, {"done": {"response": answer, "mode": "AI"}}]
        )
        + "\n"
    )
    page.route(
        "**/api/chat/stream",
        lambda route: route.fulfill(body=body, content_type="application/x-ndjson"),
    )
    page.goto(os.getenv("UI_URL", "http://127.0.0.1:5173"), wait_until="networkidle")
    page.route(
        "**/api/analyze-profile/stream",
        lambda route: route.fulfill(
            body="".join(
                json.dumps({"stage": s}) + "\n"
                for s in [
                    "profile_parser",
                    "reference_search",
                    "career_coach",
                    "curriculum",
                ]
            ),
            content_type="application/x-ndjson",
        ),
    )
    click("New roadmap")
    page.get_by_label("Target role").fill("Data Analyst")
    click("Create roadmap")
    page.locator("dialog[open]").wait_for()
    click("Cancel")
    page.locator("dialog").wait_for(state="detached")
    if width < 1001:
        click("Menu")
    click("AI advisor")

    def ask():
        page.get_by_label("Ask the advisor").fill("Give me an example")
        click("Send message")

    ask()
    page.locator(".thinking i").first.wait_for()
    page.locator(".typing p").first.wait_for()
    assert "Step 44" not in page.locator(".typing").inner_text()
    page.wait_for_function("document.querySelector('.messages').scrollTop>80")
    log = page.locator(".messages")
    log.evaluate("el=>{el.scrollTop=5; el.dispatchEvent(new Event('scroll'))}")
    page.locator(".jump").wait_for()
    page.wait_for_timeout(300)
    assert log.evaluate("el=>el.scrollTop") < 10
    click("Latest ↓")
    page.wait_for_function("document.querySelector('.messages').scrollTop>40")
    click("Stop response")
    page.locator(".typing").wait_for(state="detached")
    page.get_by_text("Stopped", exact=True).wait_for()
    page.emulate_media(reduced_motion="reduce")
    ask()
    page.get_by_text("Step 44", exact=True).first.wait_for()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert not errors, errors
    print("Motion checks passed", width)
    page.close()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
    for size in (1440, 375):
        run(browser, size)
    browser.close()
