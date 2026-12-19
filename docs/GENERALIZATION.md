# Generalization rules

How a project-baked agent spec becomes a stack-agnostic, project-discovering one.

**Golden rule:** *keep how a stack works; remove which project it is.* The Spring Boot, React,
Docker and coturn templates are correct and stay. What gets removed is project **identity** —
service names, entity names, IPs, project ids, realms — replaced by a read from
[`PROJECT-PROFILE.md`](../PROJECT-PROFILE.md).

**Never delete a rich example.** Demote it to a labelled callout (R6). Concrete references teach;
they just must not read as mandates.

## The six transform rules

### R1 — Discover services, do not hardcode
- **Before:** `service_name: auth-service | room-service | signaling-service | gateway`
- **After:** "the service named in the task — from the PROFILE's `services` list, detected from
  `docker-compose*.yml` plus top-level manifest dirs. Do not assume a fixed service set."
- Applies to: all five orchestrators; controller, config, network, k8s, migration, contract agents;
  log-tailer, health-poller, env-validator, port-checker.

### R2 — Derive the domain from the contract, not from baked entities
Keep the data-layer and UI templates; swap the baked entities and routes for contract-driven ones.
- **Before:** entities `User`, `Room`; routes `/login`, `/room/:roomId`.
- **After:** "the entities and routes named in the API contract passed to you." Keep one labelled
  example.
- Applies to: model, service, controller, pages, router, migration, sql-writer, contract, uat.

### R3 — Deploy-identity constants become documented reads
Every value that identifies one deployment is replaced by a discovery step, never a literal:

| Kind of baked token | Replace with |
|---|---|
| public IP, domain | read from `.env` / compose / infra config |
| cloud project id, service account | `gcloud config get-value project`, or project infra config |
| account e-mail | `gcloud auth list` active account |
| cloud instance name, region | project infra config, or `aws configure` |
| TURN realm | `${TURN_REALM}` from `.env`, default = project name |
| any password or secret | a generated secret — **never a literal, not even in an example** |
| base package | PROFILE `base-package` |

- Applies to: aws, gcloud, turn, secrets, security, oauth agents; env-validator, health-poller,
  container-restarter, port-checker, ice-tester.

### R4 — Keep tech templates, guard them with stack detection
Do not delete the Spring Boot / Maven / Vite / Node templates. Gate them:
"If the detected stack is JVM/Spring → *(Spring template)*. If Node → *(Node template)*. Otherwise
detect the stack's idiom (Python/FastAPI, Go) and adapt."
- Applies to: build, docker, test, tsc, service, config agents; backend and frontend orchestrators.

### R5 — Parameterize the base package
- **Before:** `com.varsha.{service}`
- **After:** "`<base-package>.<service>`, where `<base-package>` is the PROFILE's `base-package`,
  detected from `pom.xml <groupId>`, defaulting to `com.varsha`."

### R6 — Demote surviving project narrative to a labelled example
```
> **Example — ExampleApp (illustrative, not prescriptive):**
> <the original concrete text>
```
Every spec should read as "the general job, then a concrete sample".

## The Step 0 header every spec carries

> **Read the PROJECT PROFILE first** (run ledger). Take service names, ports, base package,
> entities and deploy identity from there — never assume another project's. Missing field → detect
> it, don't guess. See `PROJECT-PROFILE.md`.

## Realtime agents — reframe, do not remove

`realtime-orchestrator`, `webrtc-agent`, `websocket-agent`, `turn-agent`, `hooks-agent`,
`ice-tester`, `roommanager-agent`. The mandate "live video is the core value, route realtime here
first" becomes **"activate when PROFILE `realtime: yes`; dormant otherwise."**

## Done criteria

1. `bash scripts/check_identity.sh` passes — no project identity anywhere.
2. `python3 scripts/check_graph.py` and `check_specs.py` pass.
3. Two different worked PROFILEs both read sensibly through backend-orchestrator, model-agent and
   turn-agent.
4. The realtime set activates for a realtime PROFILE and stays dormant for a static site.
