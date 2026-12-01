"""Exercise the built SPA in Chromium against the real API and an isolated database."""

import mimetypes
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from test_api import WorkspaceTests

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "frontend/dist"


def main():
    fixture = WorkspaceTests("test_project_task_lifecycle")
    fixture.setUp()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.getenv("CHROMIUM_PATH"), args=["--no-sandbox"]
            )
            page = browser.new_page(viewport={"width": 1280, "height": 850})

            def route(request):
                from urllib.parse import urlsplit

                url = urlsplit(request.request.url)
                if url.path.startswith("/api/"):
                    res = fixture.client.request(
                        request.request.method,
                        url.path + "?" + url.query,
                        headers={
                            k: v
                            for k, v in request.request.headers.items()
                            if k in ("authorization", "content-type")
                        },
                        content=request.request.post_data,
                    )
                    request.fulfill(
                        status=res.status_code,
                        content_type="application/json",
                        body=res.content,
                    )
                else:
                    path = DIST / url.path.lstrip("/")
                    if not path.is_file():
                        path = DIST / "index.html"
                    request.fulfill(
                        body=path.read_bytes(),
                        content_type=mimetypes.guess_type(path)[0] or "text/plain",
                    )

            page.route("http://workspace.test/**", route)
            page.goto("http://workspace.test/register")

            def register(name):
                page.get_by_label("Name", exact=True).fill(name)
                page.get_by_label("Email", exact=True).fill(name + "@example.com")
                page.get_by_label("Password", exact=True).fill("workspace-tests")
                page.get_by_label("Confirm password").fill("workspace-tests")
                page.get_by_role("button", name="Create account").click()
                expect(
                    page.get_by_text("Account created.", exact=False)
                ).to_be_visible()

            def login(name):
                page.get_by_label("Email").fill(name + "@example.com")
                page.get_by_label("Password", exact=True).fill("workspace-tests")
                page.get_by_role("button", name="Sign in").click()
                expect(page.get_by_role("heading", name="Dashboard")).to_be_visible()

            register("Mira")
            page.get_by_role("link", name="Create an account").click()
            register("Noah")
            login("Mira")
            page.get_by_role("link", name="Projects", exact=True).click()
            page.get_by_text("Create project", exact=True).first.click()
            page.get_by_label("Project name").fill("Website launch")
            page.get_by_label("Description").fill(
                "Coordinate content, design and release checks."
            )
            page.get_by_role("button", name="Create project").click()
            expect(page.get_by_role("heading", name="Website launch")).to_be_visible()
            page.locator("summary").filter(has_text="Add member").click()
            page.get_by_label("Registered email").fill("noah@example.com")
            page.get_by_role("button", name="Add member").click()
            expect(page.get_by_text("noah@example.com", exact=True)).to_be_visible()
            page.get_by_role("button", name="Sign out").click()
            login("Noah")
            page.get_by_role("link", name="Website launch", exact=False).click()
            page.locator("summary").filter(has_text="Create task").click()
            page.get_by_label("Task title").fill("Review onboarding copy")
            page.get_by_label("Description").fill(
                "Check the welcome email before release."
            )
            page.get_by_label("Assignee").select_option(label="Noah · noah@example.com")
            page.get_by_role("button", name="Create task").click()
            expect(
                page.get_by_role("heading", name="Review onboarding copy")
            ).to_be_visible()
            page.get_by_text("Edit task").click()
            page.get_by_label("Status", exact=True).select_option("Completed")
            page.get_by_role("button", name="Save changes").click()
            expect(
                page.locator("dd").get_by_text("Completed", exact=True)
            ).to_be_visible()
            page.get_by_role("link", name="Dashboard").click()
            expect(
                page.locator(".stats > div")
                .filter(has_text="Completed tasks")
                .locator("b")
            ).to_have_text("1")
            page.screenshot(path=str(ROOT / "docs/screenshots/dashboard.png"))
            page.set_viewport_size({"width": 390, "height": 844})
            page.get_by_role("link", name="My tasks").click()
            expect(page.get_by_text("Review onboarding copy")).to_be_visible()
            page.get_by_label("Search tasks").fill("does not exist")
            expect(page.get_by_text("No tasks match this view.")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.get_by_role("button", name="Sign out").click()
            login("Mira")
            page.get_by_role("link", name="Website launch", exact=False).click()
            page.get_by_role("link", name="Review onboarding copy").click()
            expect(
                page.locator("dd").get_by_text("Completed", exact=True)
            ).to_be_visible()
            expect(page.get_by_text("Edit task", exact=True)).to_have_count(0)
            expect(page.get_by_role("button", name="Delete task")).to_have_count(0)
            page.unroute_all(behavior="wait")
            print("Desktop and mobile workflow passed.")
    finally:
        fixture.tearDown()


if __name__ == "__main__":
    main()
