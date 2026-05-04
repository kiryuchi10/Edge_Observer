# SOP Documentation Prompt

Create SOP documents for Edge Reader.

## Required SOPs
1. `SOP_001_LOCAL_DEV_SETUP.md`
2. `SOP_002_DOCKER_STACK_RUN.md`
3. `SOP_003_CAMERA_CALIBRATION.md`
4. `SOP_004_OPENCV_DIMENSION_MEASUREMENT.md`
5. `SOP_005_CAD_BLENDER_EXPORT.md`
6. `SOP_006_DEVICE_REGISTRY_AND_COMMANDS.md`
7. `SOP_007_RASPBERRY_PI_DEPLOYMENT.md`
8. `SOP_008_ARDUINO_ESP32_DEPLOYMENT.md`
9. `SOP_009_VALIDATION_AND_RELEASE_GATE.md`
10. `SOP_010_FIELD_TRIAGE.md`

## SOP format
Each SOP must include:
- Purpose
- Scope
- Required equipment
- Safety notes
- Preconditions
- Procedure
- Expected output
- Acceptance criteria
- Troubleshooting
- Records generated

## Spec document generation
Add template for:
- Object measurement report
- CAD generation report
- Mechanical strength/spec placeholder
- Validation report
- Hardware deployment checklist

## Safety language
State clearly: webcam/depth/NIR/thermal/ultrasonic methods do not see through opaque objects like CT/X-ray. Hidden lines are inferred from CAD assumptions unless certified scan data is imported.
