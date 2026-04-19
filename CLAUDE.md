# CLAUDE.md

This file provides guidance to Claude Code when working in this repository.

## Project Overview

**Agent Governance OS** is a control plane for enterprise AI agents.

It sits between agents and the tools/data they want to access, and enforces:

- identity
- permissions
- scoped tool access
- runtime policy checks
- human approvals
- traceability
- audit logging
- kill switch controls

This repository is in **active development**. Phase 1 (foundation) and Phase 2 (identity/auth) are complete. Phase 3 (OpenFGA + OPA integration) is next.

Do not assume existing implementations unless they are actually present in the codebase.

---

## Product Thesis

Most teams can build an agent demo.

Very few can answer:

- What agents exist in production?
- What tools can each agent access?
- Which policy allowed or blocked a given action?
- Who approved a sensitive step?
- What exactly happened during a failed or suspicious run?
- Can an agent be stopped in-flight immediately?

This system is built to answer those questions cleanly and operationally.

---

## Fundamental Architecture Rule

**Agents must never call external tools directly.**

All meaningful actions must flow through the governance layer:

```text
Agent -> SDK -> Governance Check -> Tool Gateway -> Policy Check -> Tool -> Result Scan -> Trace/Audit
```

If a proposed change creates a bypass around this flow, treat it as a design violation unless explicitly justified.

---

## Core System Components

### 1. Agent Registry

Tracks:

* tenant ownership
* metadata
* model/provider
* runtime status
* risk tier
* allowed tools

### 2. Identity & Access Control

Determines:

* who the actor is
* what they can manage
* what agents can invoke

Planned:

* Keycloak (auth)
* OpenFGA (authorization)

### 3. Policy Enforcement

Decisions:

* allow
* deny
* escalate (approval)
* redact

Planned:

* OPA

### 4. Tool Gateway

Single chokepoint for tool execution.

Responsibilities:

* validate input
* enforce policy
* resolve credentials
* execute adapter
* validate output
* emit logs/traces

### 5. Workflow Control

Supports:

* long-running runs
* approvals
* pause/resume
* cancel/kill

Planned:

* Temporal

### 6. Traceability

Captures execution flow.

Planned:

* OpenTelemetry
* Langfuse

### 7. Audit Logging

Stores immutable events.

Planned:

* PostgreSQL (metadata)
* MinIO (payloads)
* Wazuh (optional SIEM)

### 8. Kill Switch

Must:

* stop active workflows
* block future actions

### 9. Multi-Tenancy

All entities must be tenant-scoped.

### 10. Admin Console

UI for:

* admins
* security
* auditors
* approvers

---

## Design Principles

1. No direct tool access from agents
2. Separate authorization and policy
3. Every action must be attributable
4. Every run must be stoppable
5. Audit != trace
6. Tenant isolation is mandatory
7. Prefer explicit schemas
8. Prefer reliable infrastructure
9. Do not weaken governance for convenience

---

## Planned Stack

### Frontend

* React.js
* TypeScript
* Tailwind

### Backend

* FastAPI
* Python
* Pydantic
* SQLAlchemy

### Workflow

* Temporal

### Data

* PostgreSQL
* Redis
* MinIO

### Observability

* OpenTelemetry
* Langfuse

---

## Repo Structure (Expected)

```text
apps/
  admin-web/
  governance-api/
  tool-gateway/
  workflow-worker/
  audit-ingestor/

packages/
  sdk-python/
  sdk-typescript/
  common-schemas/

infra/
  docker-compose.yml
  keycloak/
  openfga/
  opa/
  temporal/
  postgres/
  redis/

policies/
  rego/

docs/
```

---

## Core Entities

* Tenant
* User
* ServiceIdentity
* Agent
* Tool
* ToolBinding
* PolicyBundle
* WorkflowRun
* Approval
* PolicyDecision
* AuditEvent
* Incident

---

## Access Model

### OpenFGA

Handles:

* relationships
* ownership
* permissions

### OPA

Handles:

* runtime conditions
* environment rules
* approval requirements
* data sensitivity

---

## Workflow Model

States:

* queued
* running
* waiting_approval
* paused
* cancelled
* failed
* completed
* killed

Steps:

* model_inference
* tool_call
* policy_check
* approval_wait
* result_scan

---

## Kill Switch Requirements

Must:

1. update agent state
2. propagate kill event
3. cancel workflows
4. block tool execution
5. log audit + incident

---

## Tool Gateway Rules

All adapters must:

* validate input/output
* enforce policy
* use scoped credentials
* emit logs/traces

---

## Coding Guidance

### General

* explicit > clever
* typed > loose
* simple > abstract

### Backend

* keep logic out of routes
* use services
* use schemas

### Frontend

* focus on clarity
* reusable components

### Database

* use Postgres
* use migrations

---

## What To Avoid

* direct tool calls
* hidden bypasses
* mixed policy logic everywhere
* untyped JSON blobs
* custom auth systems
* unnecessary microservices

---

## MVP Priorities

### Phase 1 — Foundation ✅
1. ✅ repo structure
2. ✅ infra setup (docker-compose: postgres, keycloak, openfga, opa, temporal, minio)
3. ✅ API skeleton (FastAPI, all routes)
4. ✅ DB models (all core entities)
5. ✅ agent/tool CRUD (with tests)

### Phase 2 — Identity & Auth ✅
6. ✅ auth (Keycloak) — JWT enforcement via `get_current_user`, `GOVERNANCE_AUTH_DISABLED` dev mode, `X-Tenant-ID` header passthrough
7. ✅ kill switch — full activate/deactivate/propagate/audit/incident pipeline
8. ✅ tool gateway — kill switch → policy → audit pipeline (stub tool execution)
9. ✅ Python SDK (`GovernanceClient`)

### Phase 3 — Policy & Authorization (next)
10. 🔲 OpenFGA — wire relationship checks (`infra/openfga/model.fga` exists)
11. 🔲 OPA — replace in-process evaluator with real OPA HTTP calls (`policies/rego/tool_call.rego` exists)
12. 🔲 hash-chained audit log

### Phase 4 — Runtime
13. 🔲 workflow engine (Temporal SDK integration)
14. 🔲 approvals (notifications + routing)
15. 🔲 tool adapters (real execution, replace stub)
16. 🔲 result scanning / redaction

### Phase 5 — Observability
17. 🔲 tracing (OpenTelemetry + Langfuse)
18. 🔲 MinIO audit payload archival

### Phase 6 — Hardening
19. 🔲 TypeScript SDK
20. 🔲 Alembic migrations
21. 🔲 Redis kill-switch propagation

---

**Engineering workflow / code review rule**  
- Before making any change, think critically first  
- Then make the edit and review the code carefully  
- If a bug, error, or correction appears, review the code again  
- Go back into think mode before making further changes  
- Do not make rushed fixes without re-checking the full flow  

---

**Implementation and branching approach**  
- Implement the project in small, traceable steps  
- Start with small implementations first  
- Create unique branches for small edits and focused changes  
- Keep each branch scoped to one small task or improvement  
- Use this approach so changes are easy to trace, review, and follow good software practices  

## Mental Model

This is **not an agent system**.

This is **infrastructure for controlling agents**.

Every decision should improve:

* control
* visibility
* safety
* explainability
* stoppability
