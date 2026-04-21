from shared_types import EventType, SessionCreate


def test_session_create_model():
    payload = SessionCreate(device_id="pi-01", camera_id="cam-01")
    assert payload.device_id == "pi-01"
    assert payload.camera_id == "cam-01"


def test_event_type_values():
    assert EventType.MOTION.value == "motion"
