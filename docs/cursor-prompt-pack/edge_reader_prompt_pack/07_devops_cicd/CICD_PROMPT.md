# CI/CD Prompt

Implement GitHub Actions CI/CD for Edge Reader.

## Workflows
Create `.github/workflows/ci.yml`:
- Checkout
- Set up Python
- Install backend dependencies
- Run ruff/black or basic lint
- Run pytest
- Set up Node
- Install frontend dependencies
- Run TypeScript check and frontend build
- Build Docker images for backend, frontend, edge-agent

Create `.github/workflows/release.yml`:
- Trigger on tag `v*`
- Build release ZIP containing docs, Docker Compose, scripts, firmware templates
- Upload artifact

## Quality gates
Fail CI if:
- tests fail
- frontend build fails
- backend OpenAPI generation fails
- Docker build fails

## Optional deployment
Add placeholders for:
- SSH deploy to Ubuntu server
- Docker Compose pull/up
- Raspberry Pi edge-agent update

## Release naming
Use:
```text
edge-reader-v${VERSION}.zip
```

## Secrets
Document required GitHub secrets:
- `DEPLOY_HOST`
- `DEPLOY_USER`
- `DEPLOY_SSH_KEY`
- `DOCKERHUB_USERNAME`
- `DOCKERHUB_TOKEN`
