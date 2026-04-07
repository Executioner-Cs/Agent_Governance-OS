"""Admin routes — kill switches, tenant admin."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.database import get_db
from governance_api.schemas.audit import KillSwitchCreate, KillSwitchResponse
from governance_api.schemas.common import MessageResponse
from governance_api.services.agent_service import AgentNotFound, AgentService
from governance_api.services.kill_switch_service import KillSwitchService

router = APIRouter(prefix="/admin", tags=["admin"])


def get_service(db: AsyncSession = Depends(get_db)) -> KillSwitchService:
    return KillSwitchService(db)


@router.post("/kill-switches", response_model=KillSwitchResponse, status_code=status.HTTP_201_CREATED)
async def activate_kill_switch(
    tenant_id: str,
    body: KillSwitchCreate,
    svc: KillSwitchService = Depends(get_service),
) -> KillSwitchResponse:
    """
    Activate a kill switch. Immediately:
    - Suspends affected agents
    - Kills active workflow runs
    - Creates an audit event + incident
    """
    # In production, activated_by comes from the JWT subject
    switch = await svc.activate(tenant_id, body, activated_by="admin")
    return KillSwitchResponse.model_validate(switch)


@router.get("/kill-switches", response_model=list[KillSwitchResponse])
async def list_kill_switches(
    tenant_id: str,
    active_only: bool = True,
    svc: KillSwitchService = Depends(get_service),
) -> list[KillSwitchResponse]:
    switches = await svc.list(tenant_id, active_only)
    return [KillSwitchResponse.model_validate(sw) for sw in switches]


@router.post("/kill-switches/{switch_id}/deactivate", response_model=KillSwitchResponse)
async def deactivate_kill_switch(
    tenant_id: str,
    switch_id: str,
    svc: KillSwitchService = Depends(get_service),
) -> KillSwitchResponse:
    try:
        switch = await svc.deactivate(tenant_id, switch_id, deactivated_by="admin")
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return KillSwitchResponse.model_validate(switch)


@router.get("/kill-switches/check/{agent_id}", response_model=MessageResponse)
async def check_blocked(
    tenant_id: str,
    agent_id: str,
    svc: KillSwitchService = Depends(get_service),
) -> MessageResponse:
    blocked = await svc.is_blocked(tenant_id, agent_id)
    return MessageResponse(message="blocked" if blocked else "allowed")


@router.post("/sandbox/{agent_id}/enable", response_model=MessageResponse)
async def enable_sandbox(
    tenant_id: str,
    agent_id: str,
    reason: str = "manual sandbox",
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    svc = AgentService(db)
    try:
        await svc.set_sandbox_mode(tenant_id, agent_id, enabled=True, reason=reason)
    except AgentNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return MessageResponse(message=f"sandbox enabled for {agent_id}")


@router.post("/sandbox/{agent_id}/disable", response_model=MessageResponse)
async def disable_sandbox(
    tenant_id: str,
    agent_id: str,
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    svc = AgentService(db)
    try:
        await svc.set_sandbox_mode(tenant_id, agent_id, enabled=False)
    except AgentNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return MessageResponse(message=f"sandbox disabled for {agent_id}")
