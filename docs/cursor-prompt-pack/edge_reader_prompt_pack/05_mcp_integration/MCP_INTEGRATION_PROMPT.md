# MCP / Tool Integration Prompt

Create an MCP-style integration layer for Edge Reader. The goal is to allow AI assistants, Claude Desktop, Cursor agents, or internal automation scripts to call Edge Reader capabilities as tools.

## Directory
```text
mcp/
  server.py
  config.example.json
  tools/
    capture.py
    measurement.py
    cad.py
    devices.py
    commands.py
    telemetry.py
    validation.py
  README.md
```

## Tools
Implement callable tools:
- `capture_frame(edge_agent_url, camera_id)`
- `measure_image(edge_agent_url, image_path, calibration_id)`
- `generate_blender_commands(api_url, measurement_job_id, shape_type)`
- `register_device(api_url, name, type, connection_uri, capabilities)`
- `send_command(api_url, target_device_id, command_type, payload)`
- `read_telemetry(api_url, device_id, metric_name, limit)`
- `create_validation_report(api_url, run_type, kpi_json)`

## Requirements
- Use HTTP clients with timeout and error handling.
- Return JSON-safe responses.
- Keep secrets in config or env.
- Include examples for Claude Desktop config and local CLI usage.
- Never expose unsafe radiation/X-ray construction tools.

## README must explain
- What the MCP server does.
- How to connect it to local backend/edge-agent.
- Example prompts users can ask.
- Safety limitations.
