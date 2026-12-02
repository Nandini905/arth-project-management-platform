"""Optional Chromium acceptance flow against production assets and the real test API."""
import mimetypes
import os
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import expect, sync_playwright

DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"


def test_browser_workflow(client):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH"), args=["--no-sandbox"]
        )
        page = browser.new_page(viewport={"width": 1440, "height": 900})

        def route_request(route):
            request = route.request
            url = urlsplit(request.url)
            if url.path.startswith("/api/"):
                response = client.request(request.method, url.path + ("?" + url.query if url.query else ""),
                    headers={key: value for key, value in request.headers.items() if key in {"authorization", "content-type"}},
                    content=request.post_data_buffer)
                route.fulfill(status=response.status_code, body=response.content, content_type="application/json")
                return
            path = DIST / url.path.lstrip("/")
            if not path.is_file():
                path = DIST / "index.html"
            route.fulfill(body=path.read_bytes(), content_type=mimetypes.guess_type(path)[0] or "application/octet-stream")

        page.route("http://orbit.test/**", route_request)
        page.goto("http://orbit.test/register")
        page.get_by_label("Full name").fill("Avery Morgan")
        page.get_by_label("Email address").fill("avery@example.com")
        page.get_by_label("Password", exact=True).fill("Password123")
        page.get_by_label("Confirm password").fill("Password123")
        page.get_by_role("button", name="Create account").click()
        expect(page.get_by_role("heading", name="Welcome, Avery.")).to_be_visible()
        page.get_by_role("link", name="Manage projects").click()
        page.get_by_role("button", name="New project").first.click()
        page.get_by_label("Project name").fill("Website launch")
        page.get_by_label("Description").fill("Coordinate the design and launch.")
        page.get_by_role("button", name="Create project").click()
        expect(page.get_by_role("heading", name="Website launch")).to_be_visible()
        page.get_by_role("button", name="New task").click()
        page.get_by_label("Task title").fill("Review homepage")
        page.get_by_label("Description").fill("Check the copy and layout.")
        page.locator("select[name=assignee_id]").select_option(label="Avery Morgan")
        page.get_by_label("Due date").fill("2027-03-15")
        page.get_by_role("button", name="Create task").click()
        page.get_by_role("button", name="Board").click()
        card = page.locator(".kanban-card").filter(has_text="Review homepage")
        expect(card).to_be_visible()
        card.drag_to(page.locator(".kanban-column").filter(has_text="In Progress").first)
        expect(page.locator(".kanban-column").filter(has_text="In Progress").filter(has_text="Review homepage")).to_be_visible()
        page.get_by_role("link", name="Review homepage").click()
        expect(page.get_by_role("heading", name="Review homepage")).to_be_visible()
        page.get_by_label("Status", exact=True).select_option("Completed")
        page.get_by_role("button", name="Update status").click()
        expect(page.get_by_text("Status updated.")).to_be_visible()
        page.locator('input[type=file]').set_input_files({"name": "notes.txt", "mimeType": "text/plain", "buffer": b"Test attachment"})
        page.get_by_role("button", name="Upload file").click()
        expect(page.get_by_text("notes.txt", exact=True)).to_be_visible()
        expect(page.get_by_role("heading", name="Activity timeline")).to_be_visible()
        page.get_by_role("link", name="Overview").click()
        expect(page.locator(".metric").filter(has_text="Completed").locator(".metric-value")).to_have_text("1")
        screenshot_dir = os.getenv("BROWSER_SCREENSHOTS")
        if screenshot_dir:
            page.screenshot(path=str(Path(screenshot_dir) / "dashboard.png"))
        page.set_viewport_size({"width": 390, "height": 844})
        expect(page.get_by_role("heading", name="Welcome, Avery.")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        page.get_by_role("button", name="Open navigation").click()
        page.get_by_role("link", name="All tasks").first.click()
        page.get_by_label("Search tasks").fill("no match")
        expect(page.get_by_role("heading", name="No matching tasks")).to_be_visible()
        page.unroute_all(behavior="wait")
        browser.close()
