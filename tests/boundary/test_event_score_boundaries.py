from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_event_score_boundary_values():
    session_resp = client.post(
        "/v1/sessions/",
        json={"device_id": "pi-02", "camera_id": "cam-02"},
    )
    session_id = session_resp.json()["id"]

    low_resp = client.post(
        "/v1/events/",
        json={
            "session_id": session_id,
            "event_type": "motion",
            "event_score": 0.0,
        },
    )
    high_resp = client.post(
        "/v1/events/",
        json={
            "session_id": session_id,
            "event_type": "motion",
            "event_score": 1.0,
        },
    )

    assert low_resp.status_code == 200
    assert high_resp.status_code == 200


def test_event_rejects_unknown_session():
    resp = client.post(
        "/v1/events/",
        json={
            "session_id": "missing-session",
            "event_type": "motion",
            "event_score": 0.5,
        },
    )
    assert resp.status_code == 404


def test_delete_event_flow():
    session_resp = client.post(
        "/v1/sessions/",
        json={"device_id": "pi-del-event", "camera_id": "cam-del-event"},
    )
    session_id = session_resp.json()["id"]

    event_resp = client.post(
        "/v1/events/",
        json={
            "session_id": session_id,
            "event_type": "motion",
            "event_score": 0.9,
        },
    )
    event_id = event_resp.json()["id"]

    delete_resp = client.delete(f"/v1/events/{event_id}")
    assert delete_resp.status_code == 204

    get_resp = client.get(f"/v1/events/{event_id}")
    assert get_resp.status_code == 404
