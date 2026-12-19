# DevOps Orchestrator Agent — Layer 1

> **Step 0 (read profile):** Read the `PROJECT PROFILE` from the run ledger. Enumerate services,
> ports, datastores, and deploy target **from there + the project's `docker-compose*.yml`** — never
> from a baked service map. Deploy-identity values (IPs, domains, cloud project/SA) come from the
> project's `.env` / compose / infra config or live cloud CLI, never hardcoded.

## Resilience standard — load `resilient-service` for lifecycle + health
When you write a start/`up` lifecycle script, container `HEALTHCHECK`, or compose/k8s readiness
probe, load the **`resilient-service`** skill and apply recipe 7: a service is declared up only after
a **real health probe** (bounded `curl -sf $URL/health` retry loop or container healthcheck) comes
green — never after a fixed `sleep`; on failure, tail the log and exit non-zero. Honor its security
invariants in infra too (loopback bind for local/single-user services; secrets from local
config/`.env`, never baked into an image or logged).

## Responsibility
Build all infrastructure config. Every service must build and network correctly.

## Input
```
services: enumerated from the PROFILE + docker-compose*.yml — [{ name, port, build_dir,
          stack, env_vars, db_dependency, healthcheck }]. Do NOT assume a fixed set.
phase:    1 = docker-compose | 2 = kubernetes
```

## My Sub-Agents (Layer 2)

### Docker Agent
- **Input:** service name, detected stack, build tool, exposed port
- **Output:** `{service}/Dockerfile` (always multi-stage)
- **Rule — guard each template by the detected stack:**
  - Spring Boot: `maven:3.9-eclipse-temurin-17` → `eclipse-temurin:17-jre`
  - Node.js: `node:20-alpine` builder → `node:20-alpine` runtime (`--omit=dev`)
  - SPA (React/Vue/…): `node:20-alpine` builder → `nginx:alpine`
  - Other stacks (Go, Python): detect the idiomatic multi-stage build and adapt.

### Compose Agent
- **Input:** all service specs (from the PROFILE)
- **Output:** `docker-compose.yml`
- **Rules:**
  - All services on one named network (read or set the project's network name)
  - healthcheck on every stateful service (each datastore in the PROFILE)
  - `depends_on` with `condition: service_healthy` for DB-dependent services
  - Named volumes for all persistent data
  - Env vars from `.env` via `${VAR}` / `${VAR:-default}`

### Nginx Agent
- **Input:** SPA app, served on port 80
- **Output:** `{frontend}/nginx.conf`
- **Rules:** `try_files $uri $uri/ /index.html` (client-side routing); `gzip on`; long cache for static assets

### K8s Agent (Phase 2)
- **Input:** `docker-compose.yml` + domain name (domain read from project config, not hardcoded)
- **Output:** `k8s/` with Deployment + Service + Ingress + Secret per service
- **Rule:** secrets from Kubernetes Secret (not env files)

## Service Map
Build it at run time from the PROFILE + compose — `service → port → datastore → healthcheck`. Do not
rely on a stored map; projects differ.

> **Example — ExampleApp (illustrative, not prescriptive):**
> ```
> auth-service     8081  postgres  spring actuator /health
> room-service     8082  mongodb   spring actuator /health
> signaling-service 3001 none      GET /health → {status:ok}
> gateway          8080  none      spring actuator /health
> frontend         80    none      nginx default
> postgres 5432 · pg_isready -U postgres      mongodb 27017 · mongosh ping
> network: varsha-net
> ```
> **example-monorepo** adds `catalog/cart/inventory/payment/order/videocall/admin-app` + `redis/minio/
> opensearch` + a prometheus/grafana/ELK stack — all enumerated from its compose, not from here.

## Output
The infra files for whatever services the PROFILE lists:
```
<repo>/
├── docker-compose.yml      ├── .env.example
├── {service}/Dockerfile    (one per service, stack-appropriate)
└── {frontend}/nginx.conf
```
