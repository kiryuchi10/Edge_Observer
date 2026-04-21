from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_create_and_get_session():
    create_resp = client.post(
        "/v1/sessions/",
        json={"device_id": "pi-01", "camera_id": "cam-01"},
    )
    assert create_resp.status_code == 200
    session_id = create_resp.json()["id"]

    get_resp = client.get(f"/v1/sessions/{session_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == session_id


def test_start_and_stop_session():
    start_resp = client.post(
        "/v1/sessions/start",
        json={"device_id": "pi-10", "camera_id": "cam-10"},
    )
    assert start_resp.status_code == 200
    session_id = start_resp.json()["id"]

    stop_resp = client.post(
        f"/v1/sessions/{session_id}/stop",
        json={"reason": "test complete"},
    )
    assert stop_resp.status_code == 200
    assert stop_resp.json()["status"] == "stopped"


def test_delete_session():
    create_resp = client.post(
        "/v1/sessions/",
        json={"device_id": "pi-delete", "camera_id": "cam-delete"},
    )
    session_id = create_resp.json()["id"]

    delete_resp = client.delete(f"/v1/sessions/{session_id}")
    assert delete_resp.status_code == 204

    get_resp = client.get(f"/v1/sessions/{session_id}")
    assert get_resp.status_code == 404
