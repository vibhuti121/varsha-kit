# Phase 06 — CI/CD Agent

> **Step 0 (read profile):** This lifecycle stage reads the `PROJECT PROFILE` from the run ledger.
> Services, stacks, ports, registry/image namespace, secrets, and deploy identity come from there
> (or live detection) — never assume ExampleApp's. Generate one test + build-image stage **per
> service in the PROFILE `services` list**, keyed to its stack. See `.claude/agents/PROJECT-PROFILE.md`.

**Layer:** 1 (Orchestrator)
**Triggered by:** Code Review agent — LGTM signal

## Inputs
| Input | Source |
|-------|--------|
| All source files | Development agent |
| Test commands | Testing agent |
| Docker registry credentials | Infra orchestrator |

## Pipeline Structure (Jenkinsfile)
The pipeline **shape** below is the template; the stage **rows are generated per PROFILE service**,
each running its stack's test/build command (Node → `npm ci && npm run test:ci` / `tsc --noEmit`;
JVM/Spring → `mvn test`; Go → `go test ./...`; Python → `pytest`). Detect the stack per service.

```
Checkout
  └─► Test (parallel — one branch per PROFILE service, by stack)
        ├─► <node service>: npm ci && npm run test:ci
        ├─► <spring service>: mvn test
        └─► <frontend>: npm ci && tsc --noEmit
  └─► Build Images (parallel, main branch only — one per PROFILE service)
        └─► <service>: docker build + push   (for each service in the PROFILE)
  └─► Deploy
        ├─► Phase 1: SSH + docker compose pull + up
        └─► Phase 2: kubectl set image + rollout status
```

> **Example — ExampleApp (illustrative, not prescriptive):**
> ```
> Test:  signaling-service: npm ci && npm run test:ci · auth-service: mvn test ·
>        room-service: mvn test · frontend: npm ci && tsc --noEmit
> Build: auth-service · room-service · signaling-service · gateway · frontend (docker build + push)
> ```
> For another project, generate stages from its PROFILE service set + per-service stack — not this block.

## Sub-agents Spawned
| Agent | Task | Output |
|-------|------|--------|
| Pipeline Agent | Write Jenkinsfile | `Jenkinsfile` |
| Docker Build Agent | Verify all Dockerfiles build | Validation report |
| Registry Agent | Configure image tags + push | CI environment vars |

## Image Tagging Strategy
- Format: `<registry>/<image-namespace>/<service>:<git-sha-short>` — `<registry>`/`<image-namespace>`
  from the project's CI/infra config (e.g. `.env`, Jenkins config, compose `image:` refs); default
  to the registry already referenced in the project's `docker-compose*.yml`.
- `latest` tag only on main branch
- Feature branches: tag with branch name (not deployed)

## Environment Variables in CI
Pull the secret/env set from the project's contract + integrations (the Config/Secrets agents),
not a fixed list. Common categories — name them per the project's actual integrations:
```
<oauth provider> client id / secret   → CI secret   (only if the project uses OAuth)
<auth token signing secret>           → CI secret
<registry push token>                 → CI secret
<deploy host / target>                → CI env
```

## Outputs
| Output | Location |
|--------|----------|
| Jenkinsfile | `Jenkinsfile` |
| Test reports | per-stack (e.g. `*/target/surefire-reports/*.xml`, `<node-svc>/coverage/junit.xml`) |
| Docker images | `<registry>/<image-namespace>/*:<tag>` |

> **Example — ExampleApp (illustrative, not prescriptive):**
> ```
> Image format: ghcr.io/varsha/<service>:<git-sha-short>
> CI secrets:   GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, JWT_SECRET, GHCR_TOKEN; env DEPLOY_HOST
> Reports:      */target/surefire-reports/*.xml, signaling-service/coverage/junit.xml
> ```
> For another project, read the registry namespace + secret set from its CI/infra config + contract.

## Acceptance Gate
- All tests pass in CI environment
- Docker images build and push successfully
- Deploy completes — health endpoints respond post-deploy
