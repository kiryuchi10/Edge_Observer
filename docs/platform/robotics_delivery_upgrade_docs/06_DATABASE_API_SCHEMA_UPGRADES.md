# 06. Database and API Schema Upgrades

## Core Database Tables

## robots

```sql
CREATE TABLE robots (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  status TEXT NOT NULL,
  site TEXT,
  zone TEXT,
  edge_version TEXT,
  mcu_firmware TEXT,
  model_hash TEXT,
  config_hash TEXT,
  git_commit TEXT,
  last_seen_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ DEFAULT now()
);
```

## telemetry_points

```sql
CREATE TABLE telemetry_points (
  time TIMESTAMPTZ NOT NULL,
  robot_id TEXT NOT NULL,
  metric TEXT NOT NULL,
  value DOUBLE PRECISION NOT NULL,
  unit TEXT,
  source TEXT,
  metadata JSONB
);
```

Convert to TimescaleDB hypertable:

```sql
SELECT create_hypertable('telemetry_points', 'time', if_not_exists => TRUE);
```

## control_commands

```sql
CREATE TABLE control_commands (
  id TEXT PRIMARY KEY,
  robot_id TEXT NOT NULL,
  command TEXT NOT NULL,
  payload JSONB,
  status TEXT NOT NULL,
  ack_latency_ms DOUBLE PRECISION,
  issued_by TEXT,
  issued_at TIMESTAMPTZ DEFAULT now(),
  ack_at TIMESTAMPTZ,
  error_message TEXT
);
```

## release_gate_evaluations

```sql
CREATE TABLE release_gate_evaluations (
  id TEXT PRIMARY KEY,
  deployment_id TEXT NOT NULL,
  environment TEXT NOT NULL,
  model_hash TEXT,
  config_hash TEXT,
  git_commit TEXT,
  result TEXT NOT NULL,
  metrics JSONB NOT NULL,
  thresholds JSONB NOT NULL,
  fail_reasons JSONB,
  evaluated_at TIMESTAMPTZ DEFAULT now()
);
```

## incidents

```sql
CREATE TABLE incidents (
  id TEXT PRIMARY KEY,
  robot_id TEXT,
  severity TEXT NOT NULL,
  category TEXT NOT NULL,
  symptom TEXT NOT NULL,
  status TEXT NOT NULL,
  root_cause TEXT,
  bundle_uri TEXT,
  created_at TIMESTAMPTZ DEFAULT now(),
  updated_at TIMESTAMPTZ DEFAULT now()
);
```

## model_registry

```sql
CREATE TABLE model_registry (
  model_hash TEXT PRIMARY KEY,
  model_name TEXT NOT NULL,
  model_version TEXT NOT NULL,
  architecture TEXT,
  dataset_version TEXT,
  export_format TEXT,
  edge_target TEXT,
  metrics JSONB,
  artifact_uri TEXT,
  created_at TIMESTAMPTZ DEFAULT now()
);
```

## API Contracts

## Health

```http
GET /api/health
```

Response:

```json
{
  "status": "ok",
  "services": {
    "postgres": "ok",
    "redis": "ok",
    "edge_agents": "degraded"
  }
}
```

## Control Command

```http
POST /api/control/command
```

Request:

```json
{
  "robot_id": "robot-001",
  "command": "E_STOP",
  "payload": {},
  "reason": "operator emergency stop"
}
```

Response:

```json
{
  "command_id": "cmd_001",
  "status": "PUBLISHED",
  "robot_id": "robot-001"
}
```

## Telemetry Ingest

```http
POST /api/telemetry/ingest
```

Request:

```json
{
  "robot_id": "robot-001",
  "points": [
    {
      "time": "2026-04-28T18:00:00Z",
      "metric": "latency_p95_ms",
      "value": 132,
      "unit": "ms",
      "metadata": {"source": "edge-agent"}
    }
  ]
}
```

## Release Gate Evaluate

```http
POST /api/release/evaluate
```

Request:

```json
{
  "deployment_id": "dep_001",
  "environment": "staging",
  "robot_ids": ["robot-001", "robot-002"],
  "time_window_minutes": 30
}
```

## Triage Bundle

```http
POST /api/triage/bundle
```

Request:

```json
{
  "robot_id": "robot-001",
  "symptom": "grasp_fail",
  "time_start": "2026-04-28T17:50:00Z",
  "time_end": "2026-04-28T18:00:00Z"
}
```

Response:

```json
{
  "bundle_id": "bundle_001",
  "status": "CREATED",
  "uri": "s3://triage/bundle_001.zip"
}
```
