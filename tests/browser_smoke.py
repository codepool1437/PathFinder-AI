import os
import tempfile
from pathlib import Path

tmp = tempfile.TemporaryDirectory()
profile = Path(tmp.name) / "profile.pdf"
from playwright.sync_api import sync_playwright
from reportlab.pdfgen.canvas import Canvas

c = Canvas(str(profile))
c.drawString(
    22,
    600,
    "Alex knows Python, SQL, and Pandas. Data visualization is useful for trends.",
)
c.save()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))

    def run_width(width):
        p = b.new_page(viewport={"width": width, "height": 900})
        p.set_default_timeout(9000)
        errors = []
        p.on("pageerror", lambda e: errors.append(e))
        p.on("dialog", lambda d: d.accept())
        p.goto(os.getenv("UI_URL", "http://127.0.0.1:5173"), wait_until="networkidle")

        def btn(name):
            p.get_by_role("button", name=name, exact=True).first.click()

        def nav(name):
            if width < 1001:
                btn("Menu")
            btn(name)

        def see(text):
            p.get_by_text(text, exact=False).first.wait_for()

        def fit():
            assert p.evaluate(
                "document.documentElement.scrollWidth<=window.innerWidth"
            ), p.url

        fit()
        btn("New roadmap")
        p.locator("input[type=file]").set_input_files(str(profile))
        see("Review the imported skills")
        p.get_by_label("Target role").fill("Data Analyst")
        p.get_by_label("Display name").fill("Jaydip")
        p.get_by_placeholder("Paste a job posting here…").fill(
            "SQL and Tableau required"
        )
        fit()
        btn("Create roadmap")
        see("Building your roadmap")
        see("Your roadmap is ready")
        see("Welcome, Jaydip")
        fit()
        btn("Start learning")
        p.locator(".detail:not(.hide) input").first.check()
        p.locator(".detail:not(.hide) textarea").fill("Weekly test")
        p.reload()
        see("1 of 12 tasks")
        assert p.locator(".detail:not(.hide) textarea").input_value() == "Weekly test"
        with p.expect_download() as d:
            btn("Calendar")
        assert (
            Path(d.value.path()).read_text(encoding="utf-8").count("BEGIN:VEVENT") == 4
        )
        fit()
        nav("Skill analysis")
        see("Detected in the job posting")
        fit()
        nav("Resources")
        p.locator("input[type=file]").set_input_files(str(profile))
        see("Alex knows Python")
        p.get_by_label("Search documents").fill("trends")
        see("Alex knows")
        fit()
        nav("AI advisor")
        p.get_by_text("Share matching PDF").click()
        p.get_by_label("Ask the advisor").fill("Which PDF contains trends?")
        btn("Send message")
        see("Matching passage")
        btn("Interview practice")
        see("Try this Data Analyst")
        fit()
        nav("Settings")
        fit()
        nav("My plans")
        fit()
        btn("Open")
        see("Welcome back, Alex")
        nav("My plans")
        btn("Delete Data Analyst")
        assert p.locator("section.card").count() == 1
        assert not errors, errors
        print(width, "passed")
        p.close()

    for width in (1440, 375):
        run_width(width)
