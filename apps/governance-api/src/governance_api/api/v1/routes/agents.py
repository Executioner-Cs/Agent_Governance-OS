from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.core.auth import CurrentUser, get_current_user
from governance_api.database import get_db
from governance_api.schemas.agent import AgentCreate, AgentResponse, AgentUpdate
from governance_api.schemas.common import MessageResponse
from governance_api.services.agent_service import AgentNotFound, AgentService

router = APIRouter(prefix="/agents", tags=["agents"])


def get_service(db: AsyncSession = Depends(get_db)) -> AgentService:
    return AgentService(db)


@router.post("", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    body: AgentCreate,
    svc: AgentService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> AgentResponse:
    agent = await svc.create(user.tenant_id, body)
    return AgentResponse.model_validate(agent)


@router.get("", response_model=list[AgentResponse])
async def list_agents(
    skip: int = 0,
    limit: int = 50,
    svc: AgentService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> list[AgentResponse]:
    agents = await svc.list(user.tenant_id, skip, limit)
    return [AgentResponse.model_validate(a) for a in agents]


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: str,
    svc: AgentService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> AgentResponse:
    try:
        agent = await svc.get(user.tenant_id, agent_id)
    except AgentNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return AgentResponse.model_validate(agent)


@router.patch("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: str,
    body: AgentUpdate,
    svc: AgentService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> AgentResponse:
    try:
        agent = await svc.update(user.tenant_id, agent_id, body)
    except AgentNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return AgentResponse.model_validate(agent)


@router.delete("/{agent_id}", response_model=MessageResponse)
async def delete_agent(
    agent_id: str,
    svc: AgentService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> MessageResponse:
    try:
        await svc.delete(user.tenant_id, agent_id)
    except AgentNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return MessageResponse(message="Agent deleted")


@router.post("/{agent_id}/suspend", response_model=AgentResponse)
async def suspend_agent(
    agent_id: str,
    svc: AgentService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> AgentResponse:
    try:
        agent = await svc.suspend(user.tenant_id, agent_id)
    except AgentNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return AgentResponse.model_validate(agent)


@router.post("/{agent_id}/terminate", response_model=AgentResponse)
async def terminate_agent(
    agent_id: str,
    svc: AgentService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> AgentResponse:
    try:
        agent = await svc.terminate(user.tenant_id, agent_id)
    except AgentNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return AgentResponse.model_validate(agent)
