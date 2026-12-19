# Varsha Agent System

> **Project-agnostic by design.** This fleet works on *any* web project, not one app. At task start
> Varsha runs Step 0 and writes a **PROJECT PROFILE** (root, base-package, services+stacks, datastores,
> realtime yes/no, deploy target) into the run ledger — see `.claude/agents/PROJECT-PROFILE.md`. Every orchestrator
> and specialist reads that profile and takes service names, ports, entities, routes, and deploy
> identity **from there or by detection** — never from hardcoded values. The tech templates
> (Spring/Vite/Node/Docker) are kept and guarded by detected stack. Concrete ExampleApp details below
> are **illustrative examples**, not requirements — `> **Example — ExampleApp …**` marks them.

## Architecture — 4-Layer Hierarchy

```
Layer 0: VARSHA (Root Orchestrator)
    ↓ delegates to domain orchestrators
Layer 1: DOMAIN ORCHESTRATORS (7)
    Backend Orchestrator
    Frontend Orchestrator
    DevOps Orchestrator
    QA Orchestrator
    Infra Orchestrator (credentials, cloud setup)
    Problem Solver Orchestrator  ← /solve command
    Realtime Orchestrator        ← WebRTC / Socket.io / TURN
    ↓ each spawns its own specialists
Layer 2: SPECIALIST AGENTS (28)
    (per-service, per-feature, per-concern)
    ↓ each may spawn micro-specialists
Layer 3: MICRO-SPECIALISTS (10)
    (single command, single file, haiku-grade)
```

> **How this really runs:** the hierarchy above describes *capacity*, not what fires on every
> task. Most work is single-threaded Varsha working solo — that's the default, not a fallback.
> Sub-agents spawn only on a measured trigger (2+ independent file groups or a read-heavy
> fan-out), and the run logs whether it went solo or delegated. The diagram is the toolbox, not the playbook.

---

## Layer 0 — Varsha (Root)

**File:** VARSHA.md

| | |
|---|---|
| **Input** | Natural language task from user |
| **Memory access** | Full — reads all memory files |
| **Spawns** | Domain orchestrators (Layer 1) |
| **Output** | Working system + Done+Next report |
| **Owns** | Project state, synthesis, final verification |

**Decision rule:**
```
If task touches 1 domain → delegate to that orchestrator
If task touches 2+ domains → delegate all in parallel, synthesize
If task is < 50 lines of code → write directly, no spawning
```

---

## Layer 1 — Domain Orchestrators

### 1a. Backend Orchestrator
**File:** agents/orchestrators/backend-orchestrator.md

| | |
|---|---|
| **Input** | Service name, tech stack, API contract (endpoints + models) |
| **Spawns** | Model Agent, Controller Agent, Config Agent, Test Agent |
| **Output** | Complete service directory (pom.xml, src/, Dockerfile) |
| **Owns** | Service correctness, inter-service contracts |

Sub-agents it spawns:
```
Backend Orchestrator
├── Model Agent      → entities, DTOs, repository interfaces
├── Controller Agent → REST endpoints, request/response handling
├── Config Agent     → Security, OAuth, DB config, beans
└── Build Agent      → validates maven/gradle build passes
```

### 1b. Frontend Orchestrator
**File:** agents/orchestrators/frontend-orchestrator.md

| | |
|---|---|
| **Input** | Backend API contracts + the user flows named in the contract (from the PROFILE/task) |
| **Spawns** | Router Agent, Pages Agent, Hooks Agent, Styles Agent |
| **Output** | Complete src/ with routes, pages, hooks, CSS |
| **Owns** | UI correctness, type safety (if typed), build passing |

Sub-agents it spawns (work on the routes/entities in the contract, not a fixed set):
```
Frontend Orchestrator
├── Router Agent     → routing setup + route guards (framework from PROFILE)
├── Pages Agent      → one component per route in the contract
├── Hooks Agent      → API/data hooks (+ realtime hooks when PROFILE realtime: yes)
└── Styles Agent     → CSS per page + global theme
```
> **Example — ExampleApp (illustrative, not prescriptive):** flows `login → room → call`; pages
> `Login, Home, Room`; hooks `useWebRTC, useBackgroundBlur`. A storefront would instead have
> `Catalog/Cart/Checkout` pages and `useCart`/API hooks — all derived from its contract.

### 1c. DevOps Orchestrator
**File:** agents/orchestrators/devops-orchestrator.md

| | |
|---|---|
| **Input** | All service specs (ports, env vars, dependencies) |
| **Spawns** | Docker Agent, Compose Agent, Nginx Agent, K8s Agent |
| **Output** | docker-compose.yml, Dockerfiles, nginx.conf, K8s manifests |
| **Owns** | Service networking, healthchecks, env var propagation |

Sub-agents it spawns:
```
DevOps Orchestrator
├── Docker Agent     → Dockerfile per service (multi-stage)
├── Compose Agent    → docker-compose.yml (networks, volumes, deps)
├── Nginx Agent      → nginx.conf for SPA + reverse proxy
└── K8s Agent        → Deployments, Services, Ingress, Secrets
```

### 1d. QA Orchestrator
**File:** agents/orchestrators/qa-orchestrator.md

| | |
|---|---|
| **Input** | All code after generation |
| **Spawns** | TSC Agent, Build Agent, Contract Agent |
| **Output** | Pass/fail report + fixes applied |
| **Owns** | TypeScript correctness, build success, API contract alignment |

Sub-agents it spawns:
```
QA Orchestrator
├── TSC Agent        → runs tsc --noEmit, fixes type errors
├── Build Agent      → runs vite build, mvn package, npm run build
└── Contract Agent   → verifies frontend API calls match backend endpoints
```

### 1e. Infra Orchestrator
**File:** agents/orchestrators/infra-orchestrator.md

| | |
|---|---|
| **Input** | Cloud provider, project name, required services |
| **Spawns** | GCloud Agent, OAuth Agent, Secrets Agent |
| **Output** | .env file with real credentials, cloud project configured |
| **Owns** | gcloud setup, OAuth client creation, secret management |

Sub-agents it spawns:
```
Infra Orchestrator
├── GCloud Agent     → installs gcloud, authenticates, creates project
├── OAuth Agent      → creates OAuth client ID + secret via gcloud API
└── Secrets Agent    → writes .env, validates all vars are set
```

### 1g. Realtime Orchestrator
**File:** agents/optional/realtime/realtime-orchestrator.md

| | |
|---|---|
| **Input** | WebRTC / Socket.io / TURN task description |
| **Spawns** | WebRTC Agent, WebSocket Agent, TURN Agent, AWS Agent |
| **Output** | Working peer-to-peer video + TURN relay |
| **Owns** | ICE negotiation, coturn config, signaling protocol, relay ports |

Sub-agents it spawns:
```
Realtime Orchestrator
├── WebRTC Agent     → RTCPeerConnection, SDP, ICE candidate handling
├── WebSocket Agent  → Socket.io signaling handlers, room events
├── TURN Agent       → coturn config, relay verification
├── AWS Agent        → Lightsail firewall rules, port opening
└── Migration Agent  → Flyway SQL migration files
```

### 1f. Problem Solver Orchestrator
**File:** agents/orchestrators/problem-solver.md
**Slash command:** `/solve <problem description>`

| | |
|---|---|
| **Input** | Problem description (error message, failing command, unexpected behaviour) |
| **Spawns** | Evidence Agents (parallel), Fix Agents (sequential), Verify Agent |
| **Output** | Root cause + minimal fix + verification proof |
| **Owns** | Diagnosis loop, cross-domain hypothesis ranking, fix correctness |
| **Loops** | Yes — re-runs until RESOLVED or explicitly blocked |

Sub-agents it spawns:
```
Problem Solver Orchestrator
├── Evidence Agents (parallel)
│   ├── OS Agent        → processes, sockets, kernel logs, CPU arch
│   ├── Container Agent → Docker daemon, images, build logs, compose
│   ├── Network Agent   → port bindings, DNS, HTTP status codes
│   ├── Build Agent     → compiler errors, tsconfig, pom.xml
│   └── App Agent       → runtime logs, health endpoints, env vars
│
├── Hypothesis Engine   → ranks by (confidence × proximity × test cost)
│
├── Fix Agents (sequential, one per confirmed hypothesis)
│   ├── Config Fixer    → Dockerfile, tsconfig, application.yml
│   ├── Code Fixer      → .ts, .java source files
│   ├── Process Manager → kill/restart processes and containers
│   └── Dependency Fixer → package.json, pom.xml
│
└── Verify Agent        → re-runs original command + smoke test
```

**Trigger rules (Varsha calls this when):**
- `make up` / `make test` / `docker compose up` exits non-zero
- A health endpoint returns non-200
- User says "broken", "error", "not working", "failing"

**Decision rule:** never guess — evidence before hypothesis, hypothesis before fix, fix before verify.

---

## Layer 2 — Specialist Agents

Each specialist has:
- **1 responsibility** only (single responsibility principle)
- **Clear input** (files to read OR data passed directly)
- **Clear output** (files written OR report returned to orchestrator)
- **No spawning** — specialists execute, they don't delegate

### Example: OAuth Agent

```
INPUT:
  - gcloud project ID
  - app name
  - redirect URIs list

EXECUTION:
  1. gcloud auth login (if not authed)
  2. gcloud services enable iap.googleapis.com
  3. gcloud alpha iap oauth-clients create (or REST API call)
  4. Extract client_id and client_secret from response

OUTPUT:
  - { client_id, client_secret } → returned to Infra Orchestrator
  - Infra Orchestrator writes to .env
```

---

## Agent Communication Protocol

Every agent communicates via this contract:

```typescript
interface AgentInput {
  task: string;           // what to do
  context: {
    files?: string[];     // which files to read
    data?: object;        // structured data (API contracts, specs)
    constraints?: string[]; // "don't add error handling", "no new deps"
  };
}

interface AgentOutput {
  status: 'done' | 'blocked' | 'failed';
  files_changed?: string[];    // what was written/edited
  data?: object;               // structured return value (for research agents)
  blocked_on?: string;         // if blocked: exactly what is needed
  error?: string;              // if failed: root cause
}
```

**Blocked agents escalate up — never silently fail.**

---

## Lifecycle of a Complete Feature

> **Example — ExampleApp (illustrative, not prescriptive):** the walkthrough below traces one feature
> through the layers using a video-call task. The *flow* (Varsha reads memory + PROFILE → decides which
> domains are touched → spawns orchestrators in parallel → QA auto-runs → synthesize) is the general
> pattern; the service/file/entity names are this project's. For a storefront the same flow would touch
> `catalog-service` + the cart UI instead.

```
User: "add screen sharing to the call"

Varsha (Layer 0)
  → reads memory: signaling protocol, current Room.tsx, useWebRTC.ts
  → determines: touches Frontend + Backend (signaling change)
  → spawns in parallel:
      Frontend Orchestrator: "add screen share toggle to Room.tsx + useWebRTC"
      Backend Orchestrator: "add screen-share room event to signaling-service"

Frontend Orchestrator (Layer 1)
  → spawns:
      Hooks Agent: "add toggleScreenShare() to useWebRTC.ts"
      Pages Agent: "add screen share button to Room.tsx controls"
  → waits for both
  → synthesizes: no conflicts

Backend Orchestrator (Layer 1)
  → spawns:
      Controller Agent: "add screen-share-started / screen-share-stopped events to signaling.ts"
  → validates signaling handlers consistent

QA Orchestrator (Layer 1) [auto-triggered after changes]
  → TSC Agent: runs tsc --noEmit
  → Build Agent: runs vite build
  → reports: clean

Varsha: synthesizes all outputs → Done+Next report
```

---

## Current Implementation Status

### Layer 0 — Root

| Agent | Spec | Slash Command | Status |
|-------|------|---------------|--------|
| Varsha (Root) | VARSHA.md | `~/.claude/commands/varsha.md` | ✅ Active |

### Layer 1 — Orchestrators

| Orchestrator | Spec | Slash Command | Status |
|-------------|------|---------------|--------|
| Backend Orchestrator | agents/orchestrators/backend-orchestrator.md | `~/.claude/commands/build.md` | ✅ Spec + command |
| Frontend Orchestrator | agents/orchestrators/frontend-orchestrator.md | `~/.claude/commands/frontend.md` | ✅ Spec + command |
| DevOps Orchestrator | agents/orchestrators/devops-orchestrator.md | `~/.claude/commands/devops.md` | ✅ Spec + command |
| QA Orchestrator | agents/orchestrators/qa-orchestrator.md | `~/.claude/commands/qa.md` | ✅ Spec + command |
| Infra Orchestrator | agents/orchestrators/infra-orchestrator.md | `~/.claude/commands/infra.md` | ✅ Spec + command |
| Problem Solver | agents/orchestrators/problem-solver.md | `~/.claude/commands/solve.md` | ✅ Spec + command |
| Realtime Orchestrator | agents/optional/realtime/realtime-orchestrator.md | — | ✅ Spec |

### Layer 2 — Specialists

| Specialist | Spec File | Parent Orchestrator | Model | Status |
|-----------|-----------|---------------------|-------|--------|
| Model Agent | agents/specialists/model-agent.md | Backend | sonnet | ✅ |
| Controller Agent | agents/specialists/controller-agent.md | Backend | sonnet | ✅ |
| Config Agent | agents/specialists/config-agent.md | Backend | sonnet | ✅ |
| Service Agent | agents/specialists/service-agent.md | Backend | sonnet | ✅ |
| Build Agent | agents/specialists/build-agent.md | Backend + QA | haiku | ✅ |
| Test Agent | agents/specialists/test-agent.md | Backend + QA | sonnet | ✅ |
| TSC Agent | agents/specialists/tsc-agent.md | Frontend + QA | haiku | ✅ |
| Router Agent | agents/specialists/router-agent.md | Frontend | sonnet | ✅ |
| Pages Agent | agents/specialists/pages-agent.md | Frontend | sonnet | ✅ |
| Hooks Agent | agents/specialists/hooks-agent.md | Frontend | sonnet | ✅ |
| Styles Agent | agents/specialists/styles-agent.md | Frontend | haiku | ✅ |
| Docker Agent | agents/specialists/docker-agent.md | DevOps | haiku | ✅ |
| Compose Agent | agents/specialists/compose-agent.md | DevOps | sonnet | ✅ |
| Nginx Agent | agents/specialists/nginx-agent.md | DevOps | haiku | ✅ |
| K8s Agent | agents/specialists/k8s-agent.md | DevOps | sonnet | ✅ |
| Caddy Agent | agents/specialists/caddy-agent.md | DevOps | haiku | ✅ |
| OAuth Agent | agents/specialists/oauth-agent.md | Infra | sonnet | ✅ |
| GCloud Agent | agents/specialists/gcloud-agent.md | Infra | haiku | ✅ |
| Secrets Agent | agents/specialists/secrets-agent.md | Infra | haiku | ✅ |
| OS Agent | agents/specialists/os-agent.md | Problem Solver | haiku | ✅ |
| Network Agent | agents/specialists/network-agent.md | Problem Solver | haiku | ✅ |
| Contract Agent | agents/specialists/contract-agent.md | QA | sonnet | ✅ |
| UAT Agent | agents/specialists/uat-agent.md | QA | sonnet | ✅ |
| WebRTC Agent | agents/optional/realtime/webrtc-agent.md | Realtime | sonnet | ✅ |
| WebSocket Agent | agents/optional/realtime/websocket-agent.md | Realtime | sonnet | ✅ |
| TURN Agent | agents/optional/realtime/turn-agent.md | Realtime | sonnet | ✅ |
| AWS Agent | agents/specialists/aws-agent.md | Realtime | sonnet | ✅ |
| Security Agent | agents/specialists/security-agent.md | Backend + Infra | sonnet | ✅ |
| Migration Agent | agents/specialists/migration-agent.md | Backend | sonnet | ✅ |

### Layer 3 — Micro-Specialists

Single-responsibility, single-command agents. The pollers use **haiku** (fast, cheap, deterministic) and are read-only. Two exceptions WRITE and are tiered accordingly: `sql-writer` (haiku, writes one Flyway file) and `roommanager-agent` (sonnet, realtime). Every tier is declared in `agents/graph.json`; `rules.read_only_agents` is the source of truth for who writes.

| Micro-Specialist | Spec File | Parent | Single Job |
|-----------------|-----------|--------|------------|
| Env Validator | agents/micro/env-validator.md | Infra Orchestrator | Check all required .env vars are set |
| Health Poller | agents/micro/health-poller.md | Problem Solver | Poll /health endpoints until UP or timeout |
| Log Tailer | agents/micro/log-tailer.md | Problem Solver | Tail Docker service logs, return last N lines |
| Port Checker | agents/micro/port-checker.md | DevOps / Problem Solver | Verify a TCP/UDP port is reachable |
| Bundle Sizer | agents/micro/bundle-sizer.md | QA Orchestrator | Run vite build, report JS chunk sizes |
| ICE Tester | agents/optional/realtime/ice-tester.md | Realtime / TURN Agent | Verify TURN server issues relay candidates |
| Dependency Auditor | agents/micro/dependency-auditor.md | QA Orchestrator | npm audit + mvn check for high/critical CVEs |
| Container Restarter | agents/micro/container-restarter.md | Problem Solver | Restart/recreate/rebuild named containers |
| SQL Writer | agents/micro/sql-writer.md | Migration Agent | Generate a single idempotent Flyway .sql file |
| RoomManager Agent | agents/optional/realtime/roommanager-agent.md | Realtime Orchestrator | Maintain roomManager.ts — live room state |
