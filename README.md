# Agent Governance OS

A control plane for enterprise agents: permissions, scoped tool access, policy enforcement, human approvals, traceability, audit logs, and a real kill switch.

Most teams can build an agent demo. Very few can answer:

- What agents exist in production?
- What tools can they access?
- Who approved that action?
- What exactly happened during a bad run?
- Can we stop an agent in-flight right now?

This project exists to answer those questions without hand-wavy nonsense.

---

## What this is

**Agent Governance OS** sits between agents and the tools/data they want to use.

It provides:

- **Agent Registry** — inventory of all agents
- **Identity & Access Control** — who/what can do what
- **Policy Enforcement** — allow, deny, escalate, redact
- **Tool Gateway** — no direct tool access from agents
- **Workflow Control** — pause, resume, approval gates, cancel
- **Traceability** — end-to-end runtime traces
- **Audit Logs** — immutable, searchable evidence trail
- **Kill Switch** — stop active workflows and block future actions
- **Multi-tenancy** — per-customer isolation
- **Admin Console** — one place to govern everything

---

## Core idea

Agents should **never** call external tools directly.

Every meaningful action should look like this:

```text
Agent -> SDK -> Governance Check -> Tool Gateway -> Policy Check -> Tool -> Result Scan -> Trace/Audit
```

---

## Running the project

### Option A — One command (Docker full stack, PowerShell)

```powershell
powershell -ExecutionPolicy Bypass -File .\run-full-stack.ps1 -Action up
```

Useful commands:

```powershell
# Show status
powershell -ExecutionPolicy Bypass -File .\run-full-stack.ps1 -Action status

# Tail logs
powershell -ExecutionPolicy Bypass -File .\run-full-stack.ps1 -Action logs

# Stop everything
powershell -ExecutionPolicy Bypass -File .\run-full-stack.ps1 -Action down
```

You can also run Compose directly:

```powershell
cd .\infra
docker compose up -d --build
```

| Service | URL |
|---|---|
| Admin Web | http://127.0.0.1:5173 |
| Governance API | http://localhost:8000 |
| Swagger UI (interactive docs) | http://localhost:8000/docs |
| Redoc | http://localhost:8000/redoc |
| Keycloak | http://localhost:8080 (admin / admin) |
| Temporal UI | http://localhost:8088 |
| MinIO Console | http://localhost:9001 (governance / governance123) |

### Option B — Local terminal dev (API + Admin Web, copy-paste)

Terminal 1 (Backend API):

```powershell
# Start only infra
cd .\infra
docker compose up -d postgres

# Install and run the API
cd ..\apps\governance-api
python -m pip install -e ".[dev]"
$env:GOVERNANCE_DATABASE_URL="sqlite+aiosqlite:///./governance.db"
$env:PYTHONPATH="src"
python -m uvicorn governance_api.main:app --reload --port 8000
```

Terminal 2 (Frontend Admin Web):

```powershell
cd .\apps\admin-web
npm install
npm run dev
```

Open:

- API docs: http://localhost:8000/docs
- Admin Web: http://127.0.0.1:5173

### Run tests

```bash
cd apps/governance-api
PYTHONPATH=src python -m pytest tests/ -v
```

---

## Interacting with the app

All examples below use `curl`. You can also use the Swagger UI at **http://localhost:8000/docs**.

### 1. Health check

```bash
curl http://localhost:8000/health
```

### 2. Register an agent

```bash
curl -s -X POST "http://localhost:8000/api/v1/agents?tenant_id=acme" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Research Agent",
    "description": "Searches the web and summarises results",
    "model_provider": "anthropic",
    "model_name": "claude-opus-4-6",
    "risk_tier": "low"
  }' | jq .
```

Copy the returned `id` — you will use it as `AGENT_ID` below.

### 3. Register a tool

```bash
curl -s -X POST "http://localhost:8000/api/v1/tools?tenant_id=acme" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "web_search",
    "description": "Search the web",
    "endpoint": "http://tool-gateway/tools/web_search"
  }' | jq .
```

### 4. Bind the tool to the agent

```bash
curl -s -X POST "http://localhost:8000/api/v1/tools/bindings?tenant_id=acme" \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "<AGENT_ID>",
    "tool_id": "<TOOL_ID>"
  }' | jq .
```

### 5. Create a policy — deny a sensitive tool

```bash
curl -s -X POST "http://localhost:8000/api/v1/policies?tenant_id=acme" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "block-email",
    "description": "Prevent agents from sending email without approval",
    "rules": [
      {
        "id": "no-email",
        "conditions": {"tool_name": {"eq": "email_send"}},
        "action": "deny",
        "priority": 10
      }
    ]
  }' | jq .
```

### 6. Call a tool through the governance gateway

This is the core flow. The agent never calls tools directly — every call goes through here.

```bash
# Allowed call
curl -s -X POST "http://localhost:8000/api/v1/gateway/tool-call" \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme" \
  -d '{
    "tool_name": "web_search",
    "input_data": {"query": "latest AI news"},
    "agent_id": "<AGENT_ID>"
  }' | jq .
```

```bash
# Denied by policy
curl -s -X POST "http://localhost:8000/api/v1/gateway/tool-call" \
  -H "Content-Type: application/json" \
  -H "X-Tenant-ID: acme" \
  -d '{
    "tool_name": "email_send",
    "input_data": {"to": "user@example.com", "body": "Hello"},
    "agent_id": "<AGENT_ID>"
  }' | jq .
# Returns 403 {"code": "policy_denied", ...}
```

### 7. Create a workflow run

```bash
curl -s -X POST "http://localhost:8000/api/v1/workflows?tenant_id=acme" \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": "<AGENT_ID>",
    "trigger": {"user_message": "Summarise the latest AI research"}
  }' | jq .
```

Then start it:

```bash
curl -s -X POST "http://localhost:8000/api/v1/workflows/<RUN_ID>/start?tenant_id=acme" | jq .
```

Pause, resume, or cancel:

```bash
curl -s -X POST "http://localhost:8000/api/v1/workflows/<RUN_ID>/pause?tenant_id=acme" | jq .
curl -s -X POST "http://localhost:8000/api/v1/workflows/<RUN_ID>/resume?tenant_id=acme" | jq .
curl -s -X POST "http://localhost:8000/api/v1/workflows/<RUN_ID>/cancel?tenant_id=acme" | jq .
```

### 8. Activate the kill switch

Immediately suspends the agent, kills all active workflow runs, and creates an audit incident.

```bash
# Kill a single agent
curl -s -X POST "http://localhost:8000/api/v1/admin/kill-switches?tenant_id=acme" \
  -H "Content-Type: application/json" \
  -d '{
    "scope": "agent",
    "target_id": "<AGENT_ID>",
    "reason": "Suspicious activity detected"
  }' | jq .
```

```bash
# Kill everything in a tenant
curl -s -X POST "http://localhost:8000/api/v1/admin/kill-switches?tenant_id=acme" \
  -H "Content-Type: application/json" \
  -d '{"scope": "tenant", "reason": "Security incident"}' | jq .
```

After activating, any tool call from that agent returns `403 kill_switch_active`.

Deactivate when safe:

```bash
curl -s -X POST "http://localhost:8000/api/v1/admin/kill-switches/<SWITCH_ID>/deactivate?tenant_id=acme" | jq .
```

### 9. Query the audit log

```bash
# All events for a tenant
curl -s "http://localhost:8000/api/v1/audit/events?tenant_id=acme" | jq .

# Events for a specific agent
curl -s "http://localhost:8000/api/v1/audit/events?tenant_id=acme&agent_id=<AGENT_ID>" | jq .

# Only tool_call.denied events
curl -s "http://localhost:8000/api/v1/audit/events?tenant_id=acme&event_type=tool_call.denied" | jq .

# Incidents (kill switch activations, policy violations)
curl -s "http://localhost:8000/api/v1/audit/incidents?tenant_id=acme" | jq .
```

### 10. Use the Python SDK

Install the SDK:

```bash
pip install -e packages/sdk-python
```

```python
import asyncio
from governance_sdk import GovernanceClient, PolicyDeniedError, KillSwitchActiveError

async def main():
    async with GovernanceClient(
        base_url="http://localhost:8000",
        api_key="<service-identity-key>",
        tenant_id="acme",
        agent_id="<AGENT_ID>",
    ) as client:
        # Check governance API is up
        print("Reachable:", await client.ping())

        # Call a tool — routes through the full governance pipeline
        try:
            result = await client.call_tool(
                "web_search",
                {"query": "latest AI research"}
            )
            print("Result:", result)
        except PolicyDeniedError as e:
            print("Blocked by policy:", e)
        except KillSwitchActiveError as e:
            print("Kill switch active:", e)

asyncio.run(main())
```

---

## Repo structure

```text
apps/
  governance-api/      # FastAPI service — core governance logic
  tool-gateway/        # Tool adapter service (planned)
  workflow-worker/     # Temporal worker (planned)
  audit-ingestor/      # High-throughput audit ingestion (planned)
  admin-web/           # React admin console

packages/
  sdk-python/          # Python SDK for agents
  sdk-typescript/      # TypeScript SDK (planned)

infra/
  docker-compose.yml   # Full local stack
  keycloak/            # Identity provider config
  openfga/             # Authorization model
  opa/                 # Policy server
  postgres/            # DB init

policies/
  rego/                # OPA Rego policies for tool call decisions

docs/
```

See [ARCHITECTURE.md](./ARCHITECTURE.md) for the full system design.
