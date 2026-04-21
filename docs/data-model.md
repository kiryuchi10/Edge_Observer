# Data Model

## Session
- `id`
- `started_at`
- `ended_at`
- `device_id`
- `camera_id`
- `operator`
- `experiment_type`
- `notes`

## ROIProfile
- `id`
- `name`
- `version`
- `points_json`
- `transform_matrix_json`
- `labels_json`
- `created_at`

## EventRecord
- `id`
- `session_id`
- `timestamp`
- `roi_id`
- `event_type`
- `event_score`
- `extracted_text`
- `extracted_value`
- `unit`
- `snapshot_path`
- `raw_metadata_json`

## Snapshot
- `id`
- `session_id`
- `event_id`
- `file_path`
- `width`
- `height`
- `created_at`

## SyncQueueItem
- `id`
- `entity_type`
- `entity_id`
- `payload_json`
- `status` (`pending`, `retrying`, `sent`, `failed`)
- `retry_count`
- `last_error`
- `created_at`
- `updated_at`

## Data Constraints
- raw events are append-only
- derived metrics stored separately
- schema versions tracked for backward compatibility
