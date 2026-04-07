"""Tool Gateway — single chokepoint for all agent tool calls.

Flow per CLAUDE.md:
  Agent -> SDK -> Governance Check -> Tool Gateway -> Policy Check
        -> Tool -> Result Scan -> Trace/Audit
"""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.database import get_db
from governance_api.services.audit_service import AuditService
from governance_api.services.kill_switch_service import KillSwitchService
from governance_api.services.policy_service import PolicyService

router = APIRouter(prefix="/gateway", tags=["gateway"])


class ToolCallRequest(BaseModel):
    tool_name: str
    input_data: dict
    agent_id: str
    workflow_run_id: str | None = None


class ToolCallResponse(BaseModel):
    status: str
    output: dict | None = None
    decision: str
    matched_rule_id: str | None = None
    audit_event_id: str | None = None


@router.post("/tool-call", response_model=ToolCallResponse)
async def tool_call(
    request: Request,
    body: ToolCallRequest,
    db: AsyncSession = Depends(get_db),
) -> ToolCallResponse | JSONResponse:
    """
    Process a tool call request through the full governance pipeline:

    1. Kill switch check — block immediately if active
    2. Policy evaluation — allow / deny / escalate / redact
    3. Tool execution (stubbed; real adapters added per tool)
    4. Result scan (stub)
    5. Audit log
    """
    tenant_id = request.headers.get("X-Tenant-ID", "")
    agent_id = body.agent_id

    kill_svc = KillSwitchService(db)
    policy_svc = PolicyService(db)
    audit_svc = AuditService(db)

    # Step 1: Kill switch check
    if await kill_svc.is_blocked(tenant_id, agent_id):
        await audit_svc.log(
            tenant_id=tenant_id,
            event_type="tool_call.blocked.kill_switch",
            event_data={"tool_name": body.tool_name, "agent_id": agent_id},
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
            event_data={"tool_name": body.tool_name, "rule": decision.matched_rule_id},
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
            event_data={"tool_name": body.tool_name, "rule": decision.matched_rule_id},
            agent_id=agent_id,
            workflow_run_id=body.workflow_run_id,
        )
        # TODO: create Approval record and notify approver via webhook/Temporal
        return JSONResponse(
            status_code=403,
            content={
                "code": "policy_escalate",
                "detail": "Tool call requires human approval",
                "matched_rule_id": decision.matched_rule_id,
                "approval_id": None,  # Will be populated once Approval model is wired up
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
        event_data={
            "tool_name": body.tool_name,
            "input_data": body.input_data,
            "decision": decision.action,
        },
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
    return {k: "***REDACTED***" if k.lower() in sensitive else v for k, v in data.items()}
