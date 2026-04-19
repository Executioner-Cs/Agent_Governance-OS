from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.core.auth import CurrentUser, get_current_user
from governance_api.database import get_db
from governance_api.schemas.common import MessageResponse
from governance_api.schemas.tool import (
    ToolBindingCreate,
    ToolBindingResponse,
    ToolCreate,
    ToolResponse,
    ToolUpdate,
)
from governance_api.services.tool_service import ToolNotFound, ToolService

router = APIRouter(prefix="/tools", tags=["tools"])


def get_service(db: AsyncSession = Depends(get_db)) -> ToolService:
    return ToolService(db)


@router.post("", response_model=ToolResponse, status_code=status.HTTP_201_CREATED)
async def create_tool(
    body: ToolCreate,
    svc: ToolService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> ToolResponse:
    tool = await svc.create(user.tenant_id, body)
    return ToolResponse.model_validate(tool)


@router.get("", response_model=list[ToolResponse])
async def list_tools(
    skip: int = 0,
    limit: int = 50,
    svc: ToolService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> list[ToolResponse]:
    tools = await svc.list(user.tenant_id, skip, limit)
    return [ToolResponse.model_validate(t) for t in tools]


@router.get("/{tool_id}", response_model=ToolResponse)
async def get_tool(
    tool_id: str,
    svc: ToolService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> ToolResponse:
    try:
        tool = await svc.get(user.tenant_id, tool_id)
    except ToolNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return ToolResponse.model_validate(tool)


@router.patch("/{tool_id}", response_model=ToolResponse)
async def update_tool(
    tool_id: str,
    body: ToolUpdate,
    svc: ToolService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> ToolResponse:
    try:
        tool = await svc.update(user.tenant_id, tool_id, body)
    except ToolNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return ToolResponse.model_validate(tool)


@router.delete("/{tool_id}", response_model=MessageResponse)
async def delete_tool(
    tool_id: str,
    svc: ToolService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> MessageResponse:
    try:
        await svc.delete(user.tenant_id, tool_id)
    except ToolNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return MessageResponse(message="Tool deleted")


@router.post("/bindings", response_model=ToolBindingResponse, status_code=status.HTTP_201_CREATED)
async def bind_tool(
    body: ToolBindingCreate,
    svc: ToolService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> ToolBindingResponse:
    binding = await svc.bind(user.tenant_id, body)
    return ToolBindingResponse.model_validate(binding)


@router.get("/bindings/{agent_id}", response_model=list[ToolBindingResponse])
async def list_bindings(
    agent_id: str,
    svc: ToolService = Depends(get_service),
    _user: CurrentUser = Depends(get_current_user),
) -> list[ToolBindingResponse]:
    bindings = await svc.list_bindings(agent_id)
    return [ToolBindingResponse.model_validate(b) for b in bindings]
