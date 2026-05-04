# Hardware Edge MCU Deployment Prompt

Implement deployment support for Raspberry Pi / Jetson / Arduino / ESP32.

## Hardware roles
- Raspberry Pi / Jetson: edge-agent, camera capture, OpenCV measurement, local telemetry buffer.
- ESP32 / Arduino: servo, current sensor, ultrasonic sensor, simple actuator commands.
- Backend server: database, dashboard API, command orchestration.

## Safe command protocol
Command JSON:
```json
{
  "command_id": "uuid",
  "target": "esp32-servo-01",
  "type": "SERVO_MOVE",
  "payload": {
    "channel": 0,
    "angle_deg": 45,
    "duration_ms": 500,
    "max_current_ma": 800
  }
}
```

ACK JSON:
```json
{
  "command_id": "uuid",
  "status": "ACK",
  "actual_angle_deg": 44.8,
  "current_ma": 320,
  "timestamp_ms": 123456
}
```

## MCU safety
- Clamp servo angle to configured min/max.
- Reject commands over max speed/current.
- Watchdog timeout returns motors to safe state.
- Heartbeat every 1 second.
- Brownout/current fault telemetry.

## Raspberry Pi setup
Create script that installs:
- Python 3 venv
- OpenCV dependencies
- pyserial
- systemd service for edge-agent
- udev rule for serial devices

## Arduino/ESP32 firmware template
Create:
```text
firmware/esp32_edge_reader/
  esp32_edge_reader.ino
  protocol.md
  README.md
```

Firmware should support:
- Serial JSON line input
- SERVO_MOVE
- READ_SENSOR
- HEARTBEAT
- emergency stop
- telemetry JSON line output

## Do not include
- DIY X-ray construction
- high-voltage generation
- radiation shielding instructions
