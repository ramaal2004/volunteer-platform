import json
import threading

import pytest
import server
from playwright.sync_api import sync_playwright


@pytest.fixture
def ui_page(tmp_path, monkeypatch):
    # Create temporary test data
    data_file = tmp_path / "data.json"
    data_file.write_text(
        json.dumps({
            "opportunities": [],
            "applications": []
        }),
        encoding="utf-8"
    )

    # Protect the original project data
    monkeypatch.setattr(server, "DATA_FILE", str(data_file))

    http_server = server.HTTPServer(
        ("127.0.0.1", 0),
        server.VolunteerRequestHandler
    )

    thread = threading.Thread(
        target=http_server.serve_forever,
        daemon=True
    )
    thread.start()

    host, port = http_server.server_address

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()

        page.goto(f"http://{host}:{port}/")

        yield page

        browser.close()

    http_server.shutdown()
    thread.join()
    http_server.server_close()


def test_homepage_title(ui_page):
    assert ui_page.locator("h1").inner_text() == "منصة الفرص التطوعية الجامعية"


def test_application_form_elements(ui_page):
    assert ui_page.locator("#student_name").is_visible()
    assert ui_page.locator("#student_id").is_visible()
    assert ui_page.locator("#opportunity_id").is_visible()
    assert ui_page.locator("button[type='submit']").is_visible()