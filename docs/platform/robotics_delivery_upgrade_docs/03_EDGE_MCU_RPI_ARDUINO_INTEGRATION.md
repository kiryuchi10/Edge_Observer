# 03. Edge, MCU, Raspberry Pi, Arduino Integration

## Recommended Hardware Architecture

### Best Practical Setup

```text
Camera / Depth Camera
        ↓ USB/CSI
Raspberry Pi 5 or Jetson Orin Nano
        ↓ USB Serial / UART / WebSocket
ESP32 or Arduino
        ↓ PWM / Servo Driver
Servo Motors / Gripper
```

## Board Selection

### Raspberry Pi
Use for:

- camera capture
- edge-agent
- telemetry upload
- simple image preprocessing
- command gateway
- local health monitoring

Not ideal for:

- heavy AI inference unless using accelerator

### Jetson Nano / Orin Nano
Use for:

- segmentation inference
- grasp model inference
- TensorRT acceleration
- camera stream processing

Best for final robotics demo.

### ESP32
Use for:

- servo control
- WebSocket or MQTT control
- current sensor reading
- watchdog
- low-latency ACK

Best MCU option because it has WiFi and stronger networking than classic Arduino.

### Arduino Uno / Mega
Use for:

- simple servo control
- beginner-friendly testing
- USB serial bridge

Limitations:

- no native WiFi unless shield added
- less suitable for fleet networking

## Recommended Communication Patterns

## Option A — Fastest Prototype

```text
FastAPI Backend
  -> HTTP command
  -> Raspberry Pi edge-agent
  -> USB Serial
  -> Arduino / ESP32
  -> Servo
```

Pros:

- easy to debug
- works with USB cable
- simple serial protocol

Cons:

- less scalable than MQTT/WebSocket

## Option B — Better Fleet Design

```text
FastAPI Backend
  -> Redis pub/sub or MQTT
  -> Edge Agent
  -> ESP32 WebSocket/MQTT
  -> Servo
```

Pros:

- scalable
- better for multiple robots
- clean command/ACK loop

Cons:

- more setup complexity

## Command Schema

```json
{
  "command_id": "cmd_20260428_0001",
  "robot_id": "robot-001",
  "command": "SET_SERVO_ANGLE",
  "payload": {
    "joint": 2,
    "angle_deg": 45,
    "speed": 0.4
  },
  "safety": {
    "angle_min": 0,
    "angle_max": 180,
    "force_max_n": 15,
    "timeout_ms": 1000
  },
  "model_hash": "maskrcnn_gqcnn_v3",
  "config_hash": "cfg_abc123"
}
```

## ACK Schema

```json
{
  "command_id": "cmd_20260428_0001",
  "robot_id": "robot-001",
  "mcu_id": "esp32-a1",
  "status": "ACK",
  "latency_ms": 12,
  "servo_angles": [90, 45, 120, 80],
  "current_ma": 320,
  "jitter_rms": 0.03,
  "watchdog_reset_count": 0,
  "timestamp": "2026-04-28T18:00:00Z"
}
```

## Edge-Agent Responsibilities

The edge-agent runs on Raspberry Pi or Jetson.

Responsibilities:

- receive backend commands
- validate robot ID and command ID
- send command to MCU
- wait for ACK
- upload telemetry
- cache commands during network drop
- enforce local safety stop
- expose `/health`

## ESP32 Firmware Modules

Suggested structure:

```text
firmware/esp32/
├─ src/
│  ├─ main.cpp
│  ├─ config.h
│  ├─ command_parser.cpp
│  ├─ servo_controller.cpp
│  ├─ safety.cpp
│  ├─ telemetry.cpp
│  ├─ watchdog.cpp
│  └─ network.cpp
└─ platformio.ini
```

## Servo Safety Logic

Rules:

- Clamp every angle to mechanical range.
- Reject sudden movement above max delta.
- Smooth motion using interpolation.
- Stop if current exceeds threshold.
- Stop if no heartbeat from edge-agent.
- Send ACK/NACK for every command.

## Network Setup

### Development

```text
Laptop WiFi
  -> Raspberry Pi WiFi
  -> ESP32 USB serial
```

### Production-like

```text
Router / dedicated robot VLAN
  -> Backend server / Kubernetes cluster
  -> Edge devices
  -> MCUs
```

## Minimum Purchase List

- Raspberry Pi 5 or Jetson Orin Nano
- ESP32 DevKit
- PCA9685 servo driver
- 4–6 servo motors
- 5V/6V external servo power supply
- common ground wiring
- USB camera or depth camera
- jumper wires
- breadboard
- emergency stop button
- optional INA219 current sensor
