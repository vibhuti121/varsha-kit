# Phase 08 — Monitor Agent

> **Step 0 (read profile):** This lifecycle stage reads the `PROJECT PROFILE` from the run ledger.
> Services, ports, datastores, base package, observability stack, and deploy identity come from
> there (or live detection) — never assume ExampleApp's. Poll **every service in the PROFILE
> `services` list**; apply realtime monitoring only when PROFILE `realtime: yes`; use the PROFILE
> `observability` stack. See `.claude/agents/PROJECT-PROFILE.md`.

**Layer:** 1 (Orchestrator)
**Triggered by:** Deploy agent — successful deployment

## Inputs
| Input | Source |
|-------|--------|
| Service URLs | Deploy agent |
| Health endpoints | DevOps orchestrator |
| Log streams | Docker / K8s |

## Monitoring Dimensions

### Availability
- Health endpoint polling: every 30s per service
- Alert threshold: 2 consecutive failures → notify Layer 0

### Errors
Build the signal table from the PROFILE services + datastores; the rows below are the general
categories every backend has.
| Signal | Where to Look | Alert Condition |
|--------|---------------|-----------------|
| Auth/token validation failures | the auth/identity service logs | >10/min |
| Datastore write errors | the owning service's logs (datastore per PROFILE `datastores`) | any error |
| 5xx from the edge/gateway | gateway/edge access log (if PROFILE has one) | >1% of requests |
| *(realtime only)* connection disconnects | the signaling service logs | >50% drop rate |

### Realtime Quality — only when PROFILE `realtime: yes`
- ICE failure rate (client-side, logged via socket event)
- Offer/answer round-trip time
- Peer connection close reason

## Alerting Rules
```
IF health_check_fails(service, count=2) → page on-call
IF error_rate(edge_5xx) > 1% for 5m → notify Layer 0
# realtime only:
IF signaling_disconnect_rate > 50% for 2m → restart the signaling service
```

## Logging Config
Apply each service its stack's structured-logging idiom. The templates below are correct per stack —
use the one matching the service's detected stack; `<base-package>` = PROFILE `base-package`
(default `com.varsha`); log on the events that service actually emits.

### Node/TS service (Winston)
```
level: process.env.LOG_LEVEL || 'info'
format: json
transports: [Console, File('logs/<service>.log')]
log on: <service's significant lifecycle + error events>
```

### JVM/Spring service (SLF4J + Logback)
```xml
<logger name="<base-package>.<service>" level="INFO"/>
<!-- log on: that service's significant lifecycle + error events -->
```

For other stacks (Go, Python) use that ecosystem's structured logger (zap/zerolog, `logging`/structlog).

## Phase 2 — Observability Stack
Use the PROFILE `observability` stack (default below for a k8s deploy). Prometheus scrape path is
stack-specific (e.g. `/actuator/prometheus` for Spring; `/metrics` for most others).
```
Prometheus  → scrape the metrics endpoint from each service (per stack)
Grafana     → dashboards: request rate, error rate, latency p50/p99
Loki        → log aggregation from all pods
Alertmanager→ route alerts to Slack / PagerDuty
```

> **Example — ExampleApp (illustrative, not prescriptive):**
> - **signaling-service (Winston):** `transports: [Console, File('logs/signaling.log')]`; log on
>   connect, join-room, leave-room, offer, answer, disconnect, jwt-error.
> - **auth-service (Logback):** `<logger name="com.varsha.auth" level="INFO"/>`; log on
>   token-validated, token-invalid, oauth-success, user-created.
> - **room-service (Logback):** `<logger name="com.varsha.room" level="INFO"/>`; log on
>   room-created, room-fetched, room-not-found.
> - Error signals: JWT failures (auth-service) >10/min; MongoDB write errors (room-service) any;
>   socket disconnects (signaling-service) >50%; gateway 5xx >1%.
>
> For another project, derive loggers, events, and error signals from its PROFILE services +
> datastores + base package — not this block.

## Sub-agents Spawned
| Agent | Task |
|-------|------|
| Log Config Agent | Add Winston/Logback config to all services |
| Health Poller Agent | Continuous polling loop in CI/monitoring host |
| K8s Observability Agent | Prometheus + Grafana manifests in k8s/ |

## Outputs
| Output | Destination |
|--------|-------------|
| Logging config files | Per-service |
| Alert status | Layer 0 notification |
| Observability stack manifests | `k8s/monitoring/` |
