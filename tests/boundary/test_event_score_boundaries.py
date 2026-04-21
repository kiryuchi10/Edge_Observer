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
