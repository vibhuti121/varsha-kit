# PROJECT-PROFILE — the runtime parameterization layer

The Varsha fleet is **stack-agnostic prose + runtime discovery**. There are no config files or
templates. Instead, at the start of every task Varsha detects the active project and writes a short
**PROJECT PROFILE** block into the run ledger. Every orchestrator and specialist reads that block
*before acting* and takes service names, ports, base package, entities, and deploy identity **from
the live project** — never from baked-in text.

This is what lets the same 54 agents serve any repo, whatever its stack.

---

## Who produces it

**Varsha, at Step 0** (`commands/varsha.md`). Step 0 already does stack detection; it is
extended to also enumerate services and emit the profile below into the run ledger.

## Who consumes it

**Every agent.** Each agent's first instruction is now:

> **Step 0 (read profile):** Read the `PROJECT PROFILE` block from the run ledger. Use its
> service names, ports, base package, entities, and deploy identity. Never assume another project's
> values. If a needed field is missing, detect it from the project and note the gap — do not guess.

---

## The PROJECT PROFILE block (canonical shape)

```
PROJECT PROFILE  (auto-detected at Step 0 — <timestamp passed in by Varsha>)
root:          <abs path, e.g. /path/to/repo>
base-package:  <detect: pom.xml <groupId> / src/main/java tree; default com.varsha>
services:      <name>(<stack>,<port?>) ...   e.g. auth(spring,8081) catalog(spring) cart(spring)
                 inventory(spring) payment(spring) order(spring) videocall(spring)
                 signaling(node) gateway(spring,8080) frontend(react) admin-app(react)
datastores:    <e.g. postgres, redis, minio, opensearch>
realtime:      <yes|no> (<evidence: coturn/ dir, socket.io dep, RTCPeerConnection in src, videocall-service>)
deploy:        <e.g. docker-compose; k8s/ present; cloud=gcp|aws|oci|none>
observability: <e.g. prometheus/grafana/ELK | none>
notes:         <anything unusual the agents should know>
```

## How each field is detected (detection signals)

| Field | Signal |
|---|---|
| `root` | the cwd Varsha is invoked in |
| `base-package` | `<groupId>` in any `pom.xml`; else first `com/*` dir under `src/main/java`; default `com.varsha` |
| `services` | services in `docker-compose*.yml`; cross-check top-level dirs containing a manifest (`pom.xml`→spring, `package.json`→node/react, `go.mod`→go, `requirements.txt`/`pyproject.toml`→python) |
| ports | `ports:`/`expose:` in compose, or `server.port` in `application.yml` |
| `datastores` | infra services in compose (postgres/mongo/redis/minio/opensearch/...) |
| `realtime` | presence of `coturn/`, `socket.io` in a package.json, `RTCPeerConnection` in src, or a `*videocall*`/`*signaling*` service |
| `deploy` | `docker-compose*.yml`, `k8s/` dir, `.oci/`/`gcloud`/`aws` config, Caddyfile/nginx |
| `observability` | prometheus/grafana/elasticsearch/kibana/apm services in compose |

## Two worked examples (must both make sense)

**ExampleApp** — a small realtime app
```
base-package: com.varsha
services: auth(spring,8081) room(spring,8082) signaling(node,3001) gateway(spring,8080) frontend(react,80)
datastores: postgres, mongodb
realtime: yes (coturn + signaling-service + useWebRTC.ts)
deploy: docker-compose; k8s/ present; cloud=gcp
```

**example-monorepo** — a larger multi-service shop
```
base-package: com.varsha
services: auth(spring) catalog(spring) cart(spring) inventory(spring) payment(spring) order(spring)
          videocall(spring) signaling(node) gateway(spring) frontend(react) admin-app(react)
datastores: postgres, redis, minio, opensearch
realtime: yes (coturn + signaling-service + videocall-service)
deploy: docker-compose; cloud=none
observability: prometheus/grafana/ELK
```

---

## Rule of thumb for agents

If a value identifies *this particular project* (a service name, a port, an entity, an IP, a GCP
project, a TURN realm), it comes from the PROFILE or live detection. If a value describes *how a
stack works* (Spring Data repository pattern, a multi-stage Dockerfile, ICE negotiation), it can
stay in the agent prose as a template, guarded by the detected stack.
