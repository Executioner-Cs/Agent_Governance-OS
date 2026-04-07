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
│  │  custom) │     │  │  (Keycloak)│  │    (OPA + bundles)     │ │  │
│  └──────────┘     │  └────────────┘  └────────────────────────┘ │  │
│       │           │                                              │  │
│       │ SDK       │  ┌────────────┐  ┌────────────────────────┐ │  │
│       ▼           │  │ AuthZ      │  │    Tool Gateway        │ │  │
│  ┌──────────┐     │  │ (OpenFGA)  │  │    (single chokepoint) │ │  │
│  │Governance│     │  └────────────┘  └────────────────────────┘ │  │
│  │  SDK     │     │                                              │  │
│  └────┬─────┘     │  ┌────────────┐  ┌────────────────────────┐ │  │
│       │           │  │  Workflow  │  │    Audit Logger        │ │  │
│       │ HTTP      │  │  (Temporal)│  │    (hash-chained)      │ │  │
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

Every tool call an agent makes goes through this pipeline (no shortcuts):

```
Agent
  └─▶ GovernanceClient.call_tool(tool_name, input)
        └─▶ POST /api/v1/gateway/tool-call
              ├─ [1] Kill Switch Check      → block if any active switch applies
              ├─ [2] Identity Verification  → validate agent API key
              ├─ [3] AuthZ Check (OpenFGA)  → agent has permission to invoke tool
              ├─ [4] Policy Evaluation      → allow / deny / escalate / redact
              │       ├─ allow   → proceed
              │       ├─ deny    → return 403 + log audit event
              │       ├─ escalate→ create Approval, pause workflow, notify approver
              │       └─ redact  → proceed but strip sensitive fields from result
              ├─ [5] Tool Execution         → call tool adapter, validate I/O schema
              ├─ [6] Result Scan            → redact sensitive output fields
              └─ [7] Trace + Audit          → write AuditEvent (hash-chained)
```

## Service Map

| Service | Purpose | Port |
|---|---|---|
| governance-api | Core REST API (FastAPI) | 8000 |
| postgres | Primary data store | 5432 |
| redis | Cache + kill switch propagation | 6379 |
| keycloak | Identity provider (OIDC) | 8080 |
| openfga | Relationship-based authorization | 8081 |
| opa | Runtime policy engine (Rego) | 8181 |
| temporal | Workflow orchestration | 7233 |
| temporal-ui | Workflow dashboard | 8088 |
| minio | Object store (audit payloads) | 9000 |

## Data Model

```
Tenant
  ├─ User (role: admin | security | auditor | approver | viewer)
  ├─ ServiceIdentity (agent API keys)
  ├─ Agent (status, risk_tier, allowed_tool_ids)
  │    └─ ToolBinding (agent ↔ tool, with config)
  ├─ Tool (endpoint, input/output schema)
  ├─ PolicyBundle (rules: allow/deny/escalate/redact)
  │    └─ PolicyDecision (runtime record per evaluation)
  ├─ WorkflowRun (queued→running→completed/killed)
  │    ├─ WorkflowStep (tool_call, policy_check, approval_wait, ...)
  │    └─ Approval (pending→approved/rejected)
  ├─ AuditEvent (immutable, SHA-256 hash-chained)
  ├─ Incident (high-severity events requiring investigation)
  └─ KillSwitch (scope: global | tenant | agent)
```

## Kill Switch

Activating a kill switch immediately:
1. Sets affected agents to `suspended`
2. Kills all active/queued workflow runs → `killed`
3. Writes an `AuditEvent` (type: `kill_switch.activated`)
4. Creates an `Incident` (severity: critical)
5. All future tool calls are blocked at gateway level (kill switch check)

Scope hierarchy: `global` > `tenant` > `agent`

## Policy Engine

Policy bundles are evaluated in ascending `priority` order (lowest = first).
Rules within a bundle are also evaluated by ascending `priority`.

First matching rule wins. Default action = `allow`.

Rule conditions support:
```json
{"tool_name": {"eq": "email_send"}}
{"tool_name": {"in": ["email_send", "sms_send"]}}
{"agent_risk_tier": {"eq": "critical"}}
```

OPA (Rego) is the planned production policy engine. The current implementation
uses an in-process rule evaluator for MVP — it will be replaced by OPA queries.

## Multi-Tenancy

Every entity in the system carries a `tenant_id`. API endpoints require
`tenant_id` as a query parameter (MVP) — this will move to JWT claims once
Keycloak integration is complete.

## Audit Log Integrity

Each `AuditEvent` row stores:
```
entry_hash = SHA-256(prev_hash + event_type + str(event_data) + occurred_at)
```

The hash chain allows detection of row deletion or tampering.
Long-term: payloads move to MinIO, metadata stays in PostgreSQL.

## Repo Layout

```
apps/
  governance-api/        ← FastAPI service (source of truth for this doc)
  tool-gateway/          ← Dedicated tool adapter service (planned)
  workflow-worker/       ← Temporal worker (planned)
  audit-ingestor/        ← High-throughput audit ingestion (planned)
  admin-web/             ← React admin console (planned)

packages/
  sdk-python/            ← Python SDK for agents
  sdk-typescript/        ← TypeScript SDK (planned)
  common-schemas/        ← Shared Pydantic/Zod schemas (planned)

infra/
  docker-compose.yml     ← Local dev stack
  keycloak/              ← Realm config
  openfga/               ← Authorization model
  opa/                   ← Policy server config
  postgres/              ← DB init scripts
  temporal/              ← Worker config (planned)

policies/
  rego/                  ← OPA Rego policies

docs/                    ← Additional documentation
```
