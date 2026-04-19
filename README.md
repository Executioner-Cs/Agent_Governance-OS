# Agent Governance OS

A control plane for enterprise AI agents: identity, permissions, scoped tool access, policy enforcement, human approvals, traceability, audit logs, and a real kill switch.

Most teams can build an agent demo. Very few can answer:

- What agents exist in production?
- What tools can they access?
- Who approved that action?
- What exactly happened during a bad run?
- Can we stop an agent right now?

This project exists to answer those questions without hand-wavy nonsense.

---

## What this is

**Agent Governance OS** sits between agents and the tools/data they want to use.

```
Agent → SDK → Governance Check → Tool Gateway → Policy Check → Tool → Result Scan → Trace/Audit
```

Agents never call external tools directly. Every meaningful action flows through the governance layer.

---

## Roadmap

### Phase 1 — Foundation ✅
- [x] Repo structure
- [x] Infra (Docker Compose: Postgres, Keycloak, OpenFGA, OPA, Temporal, MinIO)
- [x] FastAPI skeleton with all core routes
- [x] Database models (Agent, Tool, Policy, Workflow, Audit, KillSwitch, Tenant)
- [x] Agent + Tool CRUD with full test coverage

### Phase 2 — Identity & Auth ✅
- [x] Keycloak realm config (roles: admin, security, auditor, approver, viewer)
- [x] JWT enforcement on all API routes via `get_current_user` dependency
- [x] `tenant_id` derived from JWT claims (not query params)
- [x] `GOVERNANCE_AUTH_DISABLED=true` dev mode with `X-Tenant-ID` header passthrough
- [x] Kill switch — activate/deactivate, suspend agents, kill workflows, audit + incident
- [x] Tool gateway — kill switch → policy → audit pipeline (stub execution)
- [x] Python SDK (`GovernanceClient`) for agent integrations

### Phase 3 — Policy & Authorization (in progress)
- [ ] OpenFGA: wire relationship checks into routes (model defined at `infra/openfga/model.fga`)
- [ ] OPA: replace in-process policy evaluator with real OPA HTTP calls (`policies/rego/tool_call.rego`)
- [ ] Hash-chained audit log (SHA-256 integrity chain on `AuditEvent`)

### Phase 4 — Runtime & Workflow
- [ ] Temporal worker: replace DB state machine with real Temporal workflows
- [ ] Approval notifications (email / webhook when escalation fires)
- [ ] Tool adapters: real tool execution in gateway (replace stub)
- [ ] Result scanning: enforce redaction rules on tool output

### Phase 5 — Observability
- [ ] OpenTelemetry instrumentation on all gateway steps
- [ ] Langfuse trace integration
- [ ] MinIO payload archival for audit events

### Phase 6 — Hardening
- [ ] TypeScript SDK
- [ ] Alembic migrations
- [ ] Redis-backed kill switch propagation (low-latency broadcast)
- [ ] Rate limiting, circuit breaker on tool adapters

---

## Running the project

### Option A — Full Docker stack

```bash
cd infra
docker compose up -d --build
```

**Or via PowerShell:**

```powershell
powershell -ExecutionPolicy Bypass -File .\run-full-stack.ps1 -Action up
```

| Service | URL |
|---|---|
| Admin Web | http://localhost:5173 |
| Governance API | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |
| Keycloak | http://localhost:8080 (admin / admin) |
| Temporal UI | http://localhost:8088 |
| MinIO Console | http://localhost:9001 (governance / governance123) |

---

### Option B — Local terminal dev (no Docker for API)

**Terminal 1 — Backend:**

```bash
cd apps/governance-api
pip install -e ".[dev]"

export GOVERNANCE_DATABASE_URL="sqlite+aiosqlite:///./governance.db"
export GOVERNANCE_AUTH_DISABLED=true
export PYTHONPATH=src

uvicorn governance_api.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**

```bash
cd apps/admin-web
npm install
npm run dev
```

- API docs: http://localhost:8000/docs
- Admin Web: http://localhost:5173

> **Auth in dev mode:** With `GOVERNANCE_AUTH_DISABLED=true`, pass `-H "X-Tenant-ID: <your-tenant>"` on every request. The API accepts any value — no JWT required.

---

### Run tests

```bash
# Backend
cd apps/governance-api
PYTHONPATH=src python -m pytest tests/ -v

# Frontend
cd apps/admin-web
npm run test:run
```

---

## Interacting with the API

All examples assume **dev mode** (`GOVERNANCE_AUTH_DISABLED=true`). Replace `X-Tenant-ID: acme` with your tenant name.

In production with Keycloak, replace `-H "X-Tenant-ID: acme"` with `-H "Authorization: Bearer <token>"`.

### 1. Health check

```bash
curl http://localhost:8000/health
```

### 2. Register an agent

```bash
curl -s -X POST http://localhost:8000/api/v1/agents \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme" \
  -d '{
    "name": "Research Agent",
    "description": "Searches the web and summarises results",
    "model_provider": "anthropic",
    "model_name": "claude-sonnet-4-6",
    "risk_tier": "low"
  }' | jq .
```

Copy the returned `id` — use it as `AGENT_ID` below.

### 3. Register a tool

```bash
curl -s -X POST http://localhost:8000/api/v1/tools \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme" \
  -d '{
    "name": "web_search",
    "description": "Search the web",
    "endpoint": "http://tool-gateway/tools/web_search"
  }' | jq .
```

### 4. Bind the tool to the agent

```bash
curl -s -X POST http://localhost:8000/api/v1/tools/bindings \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme" \
  -d '{"agent_id": "<AGENT_ID>", "tool_id": "<TOOL_ID>"}' | jq .
```

### 5. Create a policy — deny a sensitive tool

```bash
curl -s -X POST http://localhost:8000/api/v1/policies \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme" \
  -d '{
    "name": "block-email",
    "rules": [{
      "id": "no-email",
      "conditions": {"tool_name": {"eq": "email_send"}},
      "action": "deny",
      "priority": 10
    }]
  }' | jq .
```

### 6. Call a tool through the governance gateway

```bash
# Allowed call
curl -s -X POST http://localhost:8000/api/v1/gateway/tool-call \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme" \
  -d '{"tool_name": "web_search", "input_data": {"query": "AI news"}, "agent_id": "<AGENT_ID>"}' | jq .
```

```bash
# Denied by policy
curl -s -X POST http://localhost:8000/api/v1/gateway/tool-call \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme" \
  -d '{"tool_name": "email_send", "input_data": {}, "agent_id": "<AGENT_ID>"}' | jq .
# → 403 {"code": "policy_denied", ...}
```

### 7. Activate the kill switch

```bash
# Kill a single agent — immediately suspends it and kills all active workflow runs
curl -s -X POST http://localhost:8000/api/v1/admin/kill-switches \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme" \
  -d '{"scope": "agent", "target_id": "<AGENT_ID>", "reason": "Suspicious activity"}' | jq .

# Kill everything in a tenant
curl -s -X POST http://localhost:8000/api/v1/admin/kill-switches \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme" \
  -d '{"scope": "tenant", "reason": "Security incident"}' | jq .
```

Any tool call from the agent now returns `403 kill_switch_active`.

```bash
# Deactivate when safe
curl -s -X POST http://localhost:8000/api/v1/admin/kill-switches/<SWITCH_ID>/deactivate \
  -H "X-Tenant-ID: acme" | jq .
```

### 8. Query the audit log

```bash
curl -s "http://localhost:8000/api/v1/audit/events" \
  -H "X-Tenant-ID: acme" | jq .

curl -s "http://localhost:8000/api/v1/audit/events?event_type=tool_call.denied" \
  -H "X-Tenant-ID: acme" | jq .

curl -s "http://localhost:8000/api/v1/audit/incidents" \
  -H "X-Tenant-ID: acme" | jq .
```

### 9. Use the Python SDK

```bash
pip install -e packages/sdk-python
```

```python
import asyncio
from governance_sdk import GovernanceClient, PolicyDeniedError, KillSwitchActiveError

async def main():
    async with GovernanceClient(
        base_url="http://localhost:8000",
        api_key="dev-key",
        tenant_id="acme",
        agent_id="<AGENT_ID>",
    ) as client:
        print("Reachable:", await client.ping())

        try:
            result = await client.call_tool("web_search", {"query": "latest AI research"})
            print("Result:", result)
        except PolicyDeniedError as e:
            print("Blocked by policy:", e)
        except KillSwitchActiveError:
            print("Kill switch is active")

asyncio.run(main())
```

---

## Repo structure

```
apps/
  governance-api/      FastAPI service — all governance logic
  admin-web/           React admin console

packages/
  sdk-python/          Python SDK for agents

infra/
  docker-compose.yml   Full local stack
  keycloak/            Realm + role config
  openfga/             Authorization model (schema 1.1)
  opa/                 Policy server config
  postgres/            DB init scripts

policies/
  rego/                OPA Rego policies for tool call decisions
```

See [ARCHITECTURE.md](./ARCHITECTURE.md) for the full system design.
