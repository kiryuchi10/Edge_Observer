from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "healthy"


def test_device_crud(client: TestClient) -> None:
    create = client.post(
        "/api/v1/devices",
        json={
            "name": "cam-a",
            "device_type": "webcam",
            "connection_uri": "video0",
            "status": "online",
            "capabilities": {"capture": True},
        },
    )
    assert create.status_code == 200
    device_id = create.json()["id"]

    got = client.get(f"/api/v1/devices/{device_id}")
    assert got.status_code == 200
    assert got.json()["name"] == "cam-a"

    patched = client.patch(
        f"/api/v1/devices/{device_id}",
        json={"status": "offline"},
    )
    assert patched.status_code == 200
    assert patched.json()["status"] == "offline"


def test_telemetry_and_command(client: TestClient) -> None:
    d = client.post(
        "/api/v1/devices",
        json={"name": "edge", "device_type": "esp32"},
    ).json()
    did = d["id"]

    tel = client.post(
        "/api/v1/telemetry",
        json={"device_id": did, "metric_name": "cpu_temp", "metric_value": 41.2, "unit": "C"},
    )
    assert tel.status_code == 200

    cmd = client.post(
        "/api/v1/commands",
        json={"target_device_id": did, "command_type": "CAPTURE", "payload_json": {}},
    )
    assert cmd.status_code == 200
    cid = cmd.json()["id"]

    got = client.get(f"/api/v1/commands/{cid}")
    assert got.status_code == 200


def test_validation_gates_pass(client: TestClient) -> None:
    r = client.post(
        "/api/v1/validation/gates/default",
        json={
            "dimension_error_mm": 0.5,
            "edge_latency_ms": 120,
            "command_ack_rate": 0.99,
            "telemetry_loss_rate": 0.01,
            "safety_clamp_violations": 0,
        },
    )
    assert r.status_code == 200
    assert r.json()["pass_fail"] == "PASS"


def test_validation_gates_fail(client: TestClient) -> None:
    r = client.post(
        "/api/v1/validation/gates/default",
        json={"dimension_error_mm": 2.0, "safety_clamp_violations": 0},
    )
    assert r.status_code == 200
    assert r.json()["pass_fail"] == "FAIL"
