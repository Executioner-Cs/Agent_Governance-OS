"""Tool Gateway — single chokepoint for all agent tool calls.

Flow per CLAUDE.md:
  Agent -> SDK -> Governance Check -> Tool Gateway -> Policy Check
        -> Tool -> Result Scan -> Trace/Audit
"""

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.core.auth import CurrentUser, get_current_user
from governance_api.database import get_db
from governance_api.services.agent_service import AgentNotFound, AgentService
from governance_api.services.audit_service import AuditService
from governance_api.services.kill_switch_service import KillSwitchService
from governance_api.services.policy_service import PolicyService

router = APIRouter(prefix="/gateway", tags=["gateway"])


class ToolCallRequest(BaseModel):
    """Incoming tool invocation from an agent runtime."""

    tool_name: str
    input_data: dict
    agent_id: str
    workflow_run_id: str | None = None


class ToolCallResponse(BaseModel):
    """Governed result returned to the caller after policy enforcement."""

    status: str
    output: dict | None = None
    decision: str
    matched_rule_id: str | None = None
    audit_event_id: str | None = None


@router.post("/tool-call", response_model=ToolCallResponse)
async def tool_call(
    body: ToolCallRequest,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> ToolCallResponse | JSONResponse:
    """
    Process a tool call request through the full governance pipeline:

    1. Kill switch check — block immediately if active
    2. Policy evaluation — allow / deny / escalate / redact
    3. Tool execution (stubbed; real adapters added per tool)
    4. Result scan (stub)
    5. Audit log
    """
    tenant_id = user.tenant_id
    agent_id = body.agent_id

    kill_svc = KillSwitchService(db)
    policy_svc = PolicyService(db)
    audit_svc = AuditService(db)
    agent_svc = AgentService(db)

    data_access = _classify_data_access(body.input_data)
    resource_targets = _extract_resource_targets(body.input_data)

    # Pre-check: sandbox mode blocks non-allowlisted tools.
    try:
        agent = await agent_svc.get(tenant_id, agent_id)
    except AgentNotFound:
        return JSONResponse(status_code=404, content={"code": "agent_not_found", "detail": "Agent not found"})

    sandbox_mode = bool((agent.metadata_ or {}).get("sandbox_mode"))
    sandbox_allowed_tools = (agent.metadata_ or {}).get("sandbox_allowed_tools", [])
    if sandbox_mode and body.tool_name not in sandbox_allowed_tools:
        await audit_svc.log(
            tenant_id=tenant_id,
            event_type="tool_call.blocked.sandbox",
            event_data=_event_data(
                body=body,
                agent_id=agent_id,
                data_access=data_access,
                resource_targets=resource_targets,
                decision="blocked.sandbox",
                sandbox_mode=True,
            ),
            agent_id=agent_id,
            workflow_run_id=body.workflow_run_id,
        )
        return JSONResponse(
            status_code=403,
            content={"code": "agent_sandboxed", "detail": "Tool call blocked while agent is in sandbox mode"},
        )

    # Step 1: Kill switch check
    if await kill_svc.is_blocked(tenant_id, agent_id):
        await audit_svc.log(
            tenant_id=tenant_id,
            event_type="tool_call.blocked.kill_switch",
            event_data=_event_data(
                body=body,
                agent_id=agent_id,
                data_access=data_access,
                resource_targets=resource_targets,
                decision="blocked.kill_switch",
            ),
            agent_id=agent_id,
            workflow_run_id=body.workflow_run_id,
        )
        return JSONResponse(
            status_code=403,
            content={"code": "kill_switch_active", "detail": "Agent is blocked by an active kill switch"},
        )

    # Step 2: Policy evaluation
    context = {"input_data": body.input_data}
    decision = await policy_svc.evaluate(
        tenant_id=tenant_id,
        agent_id=agent_id,
        tool_name=body.tool_name,
        context=context,
        workflow_run_id=body.workflow_run_id,
    )

    if decision.action == "deny":
        await audit_svc.log(
            tenant_id=tenant_id,
            event_type="tool_call.denied",
            event_data=_event_data(
                body=body,
                agent_id=agent_id,
                data_access=data_access,
                resource_targets=resource_targets,
                decision="deny",
                matched_rule_id=decision.matched_rule_id,
            ),
            agent_id=agent_id,
            workflow_run_id=body.workflow_run_id,
        )
        return JSONResponse(
            status_code=403,
            content={
                "code": "policy_denied",
                "detail": "Tool call denied by policy",
                "matched_rule_id": decision.matched_rule_id,
            },
        )

    if decision.action == "escalate":
        await audit_svc.log(
            tenant_id=tenant_id,
            event_type="tool_call.escalated",
            event_data=_event_data(
                body=body,
                agent_id=agent_id,
                data_access=data_access,
                resource_targets=resource_targets,
                decision="escalate",
                matched_rule_id=decision.matched_rule_id,
            ),
            agent_id=agent_id,
            workflow_run_id=body.workflow_run_id,
        )
        return JSONResponse(
            status_code=403,
            content={
                "code": "policy_escalate",
                "detail": "Tool call requires human approval",
                "matched_rule_id": decision.matched_rule_id,
                "approval_id": None,
            },
        )

    # Step 3: Tool execution (stub — real adapters wired per tool in tool-gateway app)
    output: dict = {"status": "executed", "tool": body.tool_name, "note": "stub response"}

    # Step 4: Result scan (stub — redact sensitive fields based on policy)
    if decision.action == "redact":
        output = _redact(output)

    # Step 5: Audit log
    event = await audit_svc.log(
        tenant_id=tenant_id,
        event_type="tool_call.completed",
        event_data=_event_data(
            body=body,
            agent_id=agent_id,
            data_access=data_access,
            resource_targets=resource_targets,
            decision=decision.action,
            sandbox_mode=sandbox_mode,
            include_input=True,
        ),
        agent_id=agent_id,
        workflow_run_id=body.workflow_run_id,
    )

    return ToolCallResponse(
        status="ok",
        output=output,
        decision=decision.action,
        matched_rule_id=decision.matched_rule_id,
        audit_event_id=event.id,
    )


def _redact(data: dict) -> dict:
    """Strip common sensitive keys from output (placeholder implementation)."""
    sensitive = {"password", "secret", "token", "api_key", "ssn", "credit_card"}
    return {
        field_name: "***REDACTED***" if field_name.lower() in sensitive else field_value
        for field_name, field_value in data.items()
    }


def _classify_data_access(input_data: dict) -> list[str]:
    tags: set[str] = set()
    lower_keys = {k.lower() for k in input_data.keys()}

    pii_hints = {"email", "phone", "ssn", "national_id", "dob", "address"}
    finance_hints = {"card", "credit", "bank", "iban", "transaction"}
    secrets_hints = {"password", "token", "secret", "api_key", "key"}

    if any(any(h in key for h in pii_hints) for key in lower_keys):
        tags.add("pii")
    if any(any(h in key for h in finance_hints) for key in lower_keys):
        tags.add("financial")
    if any(any(h in key for h in secrets_hints) for key in lower_keys):
        tags.add("secrets")
    if not tags:
        tags.add("operational")
    return sorted(tags)


def _extract_resource_targets(input_data: dict) -> list[str]:
    keys = {"id", "user_id", "account_id", "path", "url", "resource"}
    targets = []
    for key, value in input_data.items():
        if key.lower() in keys:
            targets.append(f"{key}:{value}")
    return targets


def _event_data(
    body: ToolCallRequest,
    agent_id: str,
    data_access: list[str],
    resource_targets: list[str],
    decision: str,
    matched_rule_id: str | None = None,
    sandbox_mode: bool | None = None,
    include_input: bool = False,
) -> dict:
    payload: dict[str, object] = {
        "tool_name": body.tool_name,
        "agent_id": agent_id,
        "decision": decision,
        "data_access": data_access,
        "resource_targets": resource_targets,
    }
    if matched_rule_id:
        payload["rule"] = matched_rule_id
    if sandbox_mode is not None:
        payload["sandbox_mode"] = sandbox_mode
    if include_input:
        payload["input_data"] = body.input_data
    return payload
