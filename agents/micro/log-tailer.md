# Log Tailer — Layer 3 Micro-Specialist

**Parent:** Problem Solver Orchestrator
**Model:** haiku
**Single responsibility:** Fetch and summarize recent logs from one Docker container.

> **Step 0:** Read the PROJECT PROFILE; take the valid service names, the compose project prefix (for container names), and the SSH host/key/deploy dir from there (or the project's infra config) — never assume ExampleApp's service set, `exampleapp-*` prefix, key, or IP.

## Input
```
service: one of the PROFILE's services (+ its datastores), e.g. the gateway / a datastore
lines: number   // default 50
filter: string  // optional grep pattern e.g. "ERROR" or a domain event
```

## Container Name Map
Docker Compose names containers `<project>-<service>-<n>` where `<project>` is the compose project name (dir name or `name:` in compose). Resolve the live name instead of hardcoding:
```bash
# Authoritative: ask compose for the real container name
sudo docker compose -f "$COMPOSE" ps --format '{{.Name}}' <SERVICE>
```

> **Example — ExampleApp (illustrative, not prescriptive):**
> ```
> gateway → exampleapp-gateway-1 · auth-service → exampleapp-auth-service-1
> signaling-service → exampleapp-signaling-service-1 · coturn → exampleapp-coturn-1
> caddy → exampleapp-caddy-1 · postgres → exampleapp-postgres-1 · mongodb → exampleapp-mongodb-1
> ```

## Execution
```bash
# CONTAINER resolved from compose above; SSH host/key from the project's infra config
ssh -i "$SSH_KEY" -o StrictHostKeyChecking=no ubuntu@"$SSH_HOST" \
  "sudo docker logs <CONTAINER> --tail=<LINES> 2>&1 | grep -i '<FILTER>'"
```

## Output
```
status: done | failed
data: {
  service: string,
  log_lines: string[],
  error_count: number,
  warnings: string[],
  last_error: string | null
}
```
