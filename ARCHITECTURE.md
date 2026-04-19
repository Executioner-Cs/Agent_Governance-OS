# Architecture

## System Overview

Agent Governance OS is a **control plane** that sits between AI agents and the tools/data they want to use.
It is not an agent system. It is infrastructure for controlling agents.

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Enterprise System                            │
│                                                                      │
│  ┌──────────┐     ┌──────────────────────────────────────────────┐  │
│  │  Agent   │────▶│              Governance Layer                │  │
│  │          │     │                                              │  │
│  │ (Claude, │     │  ┌────────────┐  ┌────────────────────────┐ │  │
│  │  GPT,    │     │  │  Identity  │  │    Policy Engine       │ │  │
│  │  custom) │     │  │ (Keycloak) │  │    (OPA + bundles)     │ │  │
│  └──────────┘     │  └────────────┘  └────────────────────────┘ │  │
│       │           │                                              │  │
│       │ SDK       │  ┌────────────┐  ┌────────────────────────┐ │  │
│       ▼           │  │  AuthZ     │  │    Tool Gateway        │ │  │
│  ┌──────────┐     │  │ (OpenFGA)  │  │    (single chokepoint) │ │  │
│  │Governance│     │  └────────────┘  └────────────────────────┘ │  │
│  │  SDK     │     │                                              │  │
│  └────┬─────┘     │  ┌────────────┐  ┌────────────────────────┐ │  │
│       │           │  │  Workflow  │  │    Audit Logger        │ │  │
│       │ HTTP      │  │ (Temporal) │  │    (hash-chained)      │ │  │
│       ▼           │  └────────────┘  └────────────────────────┘ │  │
│  ┌──────────┐     │                                              │  │
│  │Governance│     │  ┌────────────┐  ┌────────────────────────┐ │  │
│  │   API    │     │  │  Kill      │  │    Trace / OTEL        │ │  │
│  │(FastAPI) │     │  │  Switch    │  │    (Langfuse)          │ │  │
│  └──────────┘     │  └────────────┘  └────────────────────────┘ │  │
│                   └──────────────────────────────────────────────┘  │
│                                    │                                 │
│                                    ▼                                 │
│                         ┌─────────────────┐                         │
│                         │  External Tools  │                         │
│                         │  (APIs, DBs,     │                         │
│                         │   services)      │                         │
│                         └─────────────────┘                         │
└─────────────────────────────────────────────────────────────────────┘
```

## Request Flow

Every tool call goes through this pipeline — no shortcuts:

```
Agent
  └─▶ GovernanceClient.call_tool(tool_name, input)
        └─▶ POST /api/v1/gateway/tool-call
              ├─ [1] Kill Switch Check      → block if any active switch applies
              ├─ [2] Identity (JWT)         → validate Bearer token via Keycloak JWKS  ✅
              ├─ [3] AuthZ Check (OpenFGA)  → agent has permission to invoke tool      🔲
              ├─ [4] Policy Evaluation      → allow / deny / escalate / redact
              │       ├─ allow   → proceed
              │       ├─ deny    → return 403 + log audit event
              │       ├─ escalate→ create Approval, pause workflow, notify approver    🔲
              │       └─ redact  → proceed but strip sensitive fields from result
              ├─ [5] Tool Execution         → call tool adapter, validate I/O schema   🔲
              ├─ [6] Result Scan            → redact sensitive output fields            🔲
              └─ [7] Trace + Audit          → write AuditEvent (hash-chained)          🔲

✅ = implemented   🔲 = planned
```

## Service Map

| Service | Purpose | Port | Status |
|---|---|---|---|
| governance-api | Core REST API (FastAPI) | 8000 | ✅ Running |
| postgres | Primary data store | 5432 | ✅ Running |
| keycloak | Identity provider (OIDC) | 8080 | ✅ Config + JWT enforcement done |
| openfga | Relationship-based authorization | 8081 | 🔲 Model defined, not wired |
| opa | Runtime policy engine (Rego) | 8181 | 🔲 Policies written, in-process evaluator used |
| temporal | Workflow orchestration | 7233 | 🔲 Config done, DB state machine only |
| temporal-ui | Workflow dashboard | 8088 | ✅ Running (no Temporal SDK yet) |
| minio | Object store (audit payloads) | 9000 | 🔲 Running, not integrated |
| redis | Cache + kill switch propagation | 6379 | 🔲 Not yet in compose |

## Authentication

**Production:** Every request requires a Keycloak-issued RS256 JWT as a Bearer token.
The `get_current_user` dependency validates the token against the Keycloak JWKS endpoint
and extracts `user_id`, `tenant_id`, and `roles` from claims.

**Development:** Set `GOVERNANCE_AUTH_DISABLED=true`. Pass `X-Tenant-ID: <tenant>` header
to set the working tenant. The API returns a synthetic admin user — no Keycloak needed.

Keycloak roles:

| Role | Access |
|---|---|
| `admin` | Full governance admin |
| `security` | Security operations, kill switch |
| `auditor` | Read-only audit access |
| `approver` | Approve / reject escalations |
| `viewer` | Read-only |

## Data Model

```
Tenant
  ├─ User (role: admin | security | auditor | approver | viewer)
  ├─ ServiceIdentity (agent API keys)
  ├─ Agent (status, risk_tier, allowed_tool_ids)
  │    └─ ToolBinding (agent ↔ tool)
  ├─ Tool (endpoint, input/output schema)
  ├─ PolicyBundle (rules: allow/deny/escalate/redact)
  │    └─ PolicyDecision (runtime record per evaluation)
  ├─ WorkflowRun (queued→running→completed/killed)
  │    ├─ WorkflowStep (tool_call, policy_check, approval_wait, ...)
  │    └─ Approval (pending→approved/rejected)
  ├─ AuditEvent (immutable, SHA-256 hash-chained — chain not yet enforced)
  ├─ Incident (high-severity events requiring investigation)
  └─ KillSwitch (scope: global | tenant | agent)
```

## Kill Switch

Activating a kill switch immediately:
1. Sets affected agents to `suspended`
2. Kills all active/queued workflow runs → `killed`
3. Writes an `AuditEvent` (type: `kill_switch.activated`)
4. Creates an `Incident` (severity: critical)
5. All future tool calls are blocked at the gateway kill-switch check

Scope hierarchy: `global` > `tenant` > `agent`

## Policy Engine

Policy bundles are evaluated in ascending `priority` order (lowest first).
Rules within a bundle are also evaluated by ascending `priority`.
First matching rule wins. Default action = `allow`.

Rule conditions:
```json
{"tool_name": {"eq": "email_send"}}
{"tool_name": {"in": ["email_send", "sms_send"]}}
{"agent_risk_tier": {"eq": "critical"}}
```

**Current:** In-process Python rule evaluator in `policy_service.py`.
**Planned:** Replace with OPA HTTP calls (`POST /v1/data/governance/tool_call/decision`).
OPA Rego policies live at `policies/rego/tool_call.rego`.

## Authorization (OpenFGA)

Authorization model is defined at `infra/openfga/model.fga` (schema 1.1).

Relationships:
- `tenant#admin` → can manage all resources in a tenant
- `tenant#member` → viewer access
- `agent#invoker` → which agents can call which tools
- `workflow_run#approver` → who can approve escalations

**Current:** Not enforced — all authenticated users in a tenant have full access.
**Planned:** Wire OpenFGA `check()` calls into route handlers for per-resource authz.

## Multi-Tenancy

Every entity carries a `tenant_id`. The authenticated user's `tenant_id` (from JWT claim or
`X-Tenant-ID` header in dev mode) scopes all database queries — no cross-tenant data leakage.

## Audit Log Integrity

Each `AuditEvent` row will store:
```
entry_hash = SHA-256(prev_hash + event_type + str(event_data) + occurred_at)
```

The hash chain allows detection of row deletion or tampering.
Long-term: payloads move to MinIO, metadata stays in PostgreSQL.

**Current:** Hash-chaining is not yet enforced (field exists in schema, not populated).

## Repo Layout

```
apps/
  governance-api/        FastAPI service (source of truth for governance logic)
  admin-web/             React + TypeScript admin console

packages/
  sdk-python/            Python SDK for agents (GovernanceClient)
  sdk-typescript/        TypeScript SDK (planned)

infra/
  docker-compose.yml     Local dev stack
  keycloak/              Realm + role config
  openfga/               Authorization model
  opa/                   Policy server config
  postgres/              DB init scripts

policies/
  rego/                  OPA Rego policies

docs/                    Additional documentation
```
