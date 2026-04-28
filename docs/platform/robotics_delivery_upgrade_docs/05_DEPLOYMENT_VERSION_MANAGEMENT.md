# 05. Deployment and Version Management

## Deployment Philosophy
Robotics deployment must be controlled more strictly than web-only software because a bad release can create unsafe physical motion.

## Environment Strategy

```text
Local Dev
  -> Docker Compose
  -> Staging Kubernetes
  -> Canary Production
  -> Full Production
```

## Version Units
Track versions independently:

- frontend version
- backend version
- edge-agent version
- MCU firmware version
- AI model version
- config version
- database migration version
- Helm chart version

## Required Version Badges in Dashboard
Live Run page should show:

```text
robot_id | edge_version | mcu_firmware | model_hash | config_hash | git_commit | deployment_id
```

## Docker Strategy

### Backend Image

- Python slim base
- non-root user
- healthcheck
- pinned requirements
- build metadata labels

### Frontend Image

- Node build stage
- nginx runtime
- SPA fallback
- security headers
- API proxy

### Edge-Agent Image

- Python base
- access to serial devices
- optional privileged mode for hardware
- systemd or docker compose deployment on edge

## Kubernetes Strategy

Use:

- Namespace per environment
- ConfigMap for non-secret config
- Secret for credentials
- Deployment for backend/frontend
- StatefulSet or managed DB for TimescaleDB
- HPA for telemetry service
- NetworkPolicy
- Readiness/liveness probes
- PodDisruptionBudget

## GitOps Flow

```text
Developer PR
  -> CI tests
  -> Docker image build
  -> push image tag
  -> update Kustomize/Helm values
  -> ArgoCD sync to dev
  -> staging gate
  -> production manual approval
```

## Release Gate Flow

```text
Deploy canary to 5%
  -> collect metrics for time window
  -> evaluate gate
  -> if PASS promote to 25%
  -> if PASS promote to 50%
  -> if PASS promote to 100%
  -> if FAIL rollback automatically
```

## Rollback Strategy

Rollback can happen at several levels:

- frontend rollback
- backend rollback
- edge-agent rollback
- model rollback
- config rollback
- MCU firmware rollback

Most important:

```text
If hardware safety metrics fail, rollback model/config first and stop unsafe commands.
```

## Git Branch Strategy

Recommended:

```text
main
├─ develop
├─ feature/dashboard-health-drawer
├─ feature/edge-agent-command-loop
├─ feature/mcu-firmware-ack
├─ feature/model-lineage
└─ hotfix/release-gate-rollback
```

## Semantic Versioning

Use:

```text
frontend: v1.4.0
backend: v1.4.0
edge-agent: v0.8.0
firmware: fw-v0.3.2
model: model-v2.1.0
config: cfg-v2026.04.28
```

## Deployment Acceptance Checklist

Before production:

- [ ] unit tests pass
- [ ] integration tests pass
- [ ] migration tested
- [ ] Docker images scan clean
- [ ] Kubernetes probes pass
- [ ] staging gate passes
- [ ] canary gate passes
- [ ] rollback tested
- [ ] E-STOP tested
- [ ] edge-agent reports version
- [ ] MCU ACK loop verified
