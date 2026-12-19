# Phase 07 — Deploy Agent

> **Step 0 (read profile):** This lifecycle stage reads the `PROJECT PROFILE` from the run ledger.
> Services, ports, registry/image namespace, k8s namespace, deploy host, IP/domain, and cloud
> target come from there (or live detection: `.env` / infra config / `gcloud`/`aws` config) —
> never assume ExampleApp's. Health-check **every service in the PROFILE `services` list**.
> See `.claude/agents/PROJECT-PROFILE.md`.

**Layer:** 1 (Orchestrator)
**Triggered by:** CI/CD agent — images pushed to registry

## Inputs
| Input | Source |
|-------|--------|
| Docker image tags | CI/CD agent |
| `docker-compose.yml` | DevOps orchestrator |
| `k8s/` manifests | DevOps orchestrator |
| `.env` | Infra orchestrator |

## Phase 1 — Docker Compose Deploy

### Steps
1. SSH to the deploy host (from the project's infra config / `.env`)
2. `docker compose pull` — pull new images
3. `docker compose up -d` — rolling replacement
4. Health check **every service in the PROFILE `services` list**
5. Tail logs for 30s for error patterns

### Rollback
- `docker compose up -d --scale <service>=0` then revert image tag in compose
- Previous image still cached on host

### Health Check Matrix
Build one row per PROFILE service from its `ports:` + health endpoint (most expose `GET /health`;
a frontend serves `GET /` → 200 HTML; a gateway typically `GET /health` → 200).
| Service | Endpoint | Expected |
|---------|----------|----------|
| `<api service>` | GET /health | `{"status":"ok"}` |
| `<gateway>` (if present) | GET /health | 200 |
| `<frontend>` | GET / | 200 HTML |

## Phase 2 — Kubernetes Deploy
`<ns>` = the project's k8s namespace (from `k8s/` manifests / infra config; default = project name).
`<registry>/<image-namespace>` from the project's CI/infra config.

### Steps
1. `kubectl set image deployment/<svc> <svc>=<registry>/<image-namespace>/<svc>:<tag> -n <ns>`
2. `kubectl rollout status deployment/<svc> -n <ns>`
3. `kubectl get pods -n <ns>` — verify all Running
4. Verify Ingress is routing correctly

### Rollback
`kubectl rollout undo deployment/<svc> -n <ns>`

> **Example — ExampleApp (illustrative, not prescriptive):**
> 5 services; namespace `exampleapp`; images `ghcr.io/varsha/<svc>:<tag>`.
> | Service | Endpoint | Expected |
> |---------|----------|----------|
> | auth-service | GET /health | `{"status":"ok"}` |
> | room-service | GET /health | `{"status":"ok"}` |
> | signaling-service | GET /health | `{"status":"ok"}` |
> | gateway | GET /health | 200 |
> | frontend | GET / | 200 HTML |
>
> e.g. `kubectl set image deployment/auth auth=ghcr.io/varsha/auth:<tag> -n exampleapp`.
> For another project, derive the service set, namespace, registry, and ports from the PROFILE +
> infra config — not this block.

## Sub-agents Spawned
| Agent | Task |
|-------|------|
| Health Check Agent | Poll all health endpoints post-deploy |
| Log Watch Agent | Tail logs for 60s, detect ERROR/FATAL patterns |

## Outputs
| Output | Format |
|--------|--------|
| Deploy status | PASS / FAIL with service breakdown |
| Health check results | Table per service |
| Rollback trigger | Boolean — sent to CI/CD agent if FAIL |
