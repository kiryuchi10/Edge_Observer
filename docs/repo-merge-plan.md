# Repo Merge Plan

## Recommended Base
`edge_reader` remains the main integration repository.

## Why
- already contains runtime/API/session flow foundations
- lower migration risk than creating a brand-new repo
- faster delivery for edge MVP

## Planned Import
`visionMapper` concepts and reusable modules move into `packages/vision-mapper`.

## Merge Phases
1. Docs-first alignment (scope, requirements, design, contracts)
2. Target directory creation
3. Mapping module import and dependency normalization
4. Event pipeline integration points
5. Data contract stabilization (session/event/snapshot/sync)
6. Edge deployment hardening (Pi + systemd + retry)

## Risk Controls
- preserve original repos until integration branch stabilizes
- merge in small PRs by module boundary
- maintain compatibility adapters during transition
- validate with synthetic sample sessions before hardware rollout
