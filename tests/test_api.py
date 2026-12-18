import json
import threading
import urllib.request

import pytest
import server


@pytest.fixture
def api_server(tmp_path, monkeypatch):
    # Create temporary test data
    data_file = tmp_path / "data.json"
    data_file.write_text(
        json.dumps({
            "opportunities": [
                {
                    "id": 1,
                    "title": "Test Opportunity",
                    "organization": "Test Organization",
                    "location": "Test Location",
                    "date": "2026-12-20"
                }
            ],
            "applications": []
        }),
        encoding="utf-8"
    )

    # Use temporary data instead of the real project data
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

    yield f"http://{host}:{port}", data_file

    http_server.shutdown()
    thread.join()
    http_server.server_close()


def test_get_opportunities(api_server):
    base_url, data_file = api_server

    with urllib.request.urlopen(
        f"{base_url}/api/opportunities"
    ) as response:
        data = json.loads(response.read().decode("utf-8"))

    assert response.status == 200
    assert len(data) == 1
    assert data[0]["title"] == "Test Opportunity"


def test_submit_application(api_server):
    base_url, data_file = api_server

    application = {
        "student_name": "Test Student",
        "student_id": "12345",
        "opportunity_id": 1
    }

    request = urllib.request.Request(
        f"{base_url}/api/apply",
        data=json.dumps(application).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request) as response:
        result = json.loads(response.read().decode("utf-8"))

    assert response.status == 201
    assert result["application"]["student_name"] == "Test Student"

    saved_data = json.loads(data_file.read_text(encoding="utf-8"))
    assert len(saved_data["applications"]) == 1