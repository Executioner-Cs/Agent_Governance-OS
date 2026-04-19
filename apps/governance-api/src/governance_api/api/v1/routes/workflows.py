from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.core.auth import CurrentUser, get_current_user
from governance_api.database import get_db
from governance_api.schemas.workflow import (
    ApprovalResolve,
    ApprovalResponse,
    WorkflowRunCreate,
    WorkflowRunResponse,
    WorkflowStepCreate,
    WorkflowStepResponse,
)
from governance_api.services.workflow_service import WorkflowNotFound, WorkflowService

router = APIRouter(prefix="/workflows", tags=["workflows"])


def get_service(db: AsyncSession = Depends(get_db)) -> WorkflowService:
    return WorkflowService(db)


@router.post("", response_model=WorkflowRunResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    body: WorkflowRunCreate,
    svc: WorkflowService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> WorkflowRunResponse:
    run = await svc.create(user.tenant_id, body)
    return WorkflowRunResponse.model_validate(run)


@router.get("", response_model=list[WorkflowRunResponse])
async def list_runs(
    agent_id: str | None = None,
    skip: int = 0,
    limit: int = 50,
    svc: WorkflowService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> list[WorkflowRunResponse]:
    runs = await svc.list(user.tenant_id, agent_id, skip, limit)
    return [WorkflowRunResponse.model_validate(r) for r in runs]


@router.get("/{run_id}", response_model=WorkflowRunResponse)
async def get_run(
    run_id: str,
    svc: WorkflowService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> WorkflowRunResponse:
    try:
        run = await svc.get(user.tenant_id, run_id)
    except WorkflowNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return WorkflowRunResponse.model_validate(run)


@router.post("/{run_id}/start", response_model=WorkflowRunResponse)
async def start_run(
    run_id: str,
    svc: WorkflowService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> WorkflowRunResponse:
    try:
        run = await svc.start(user.tenant_id, run_id)
    except WorkflowNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return WorkflowRunResponse.model_validate(run)


@router.post("/{run_id}/pause", response_model=WorkflowRunResponse)
async def pause_run(
    run_id: str,
    svc: WorkflowService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> WorkflowRunResponse:
    try:
        run = await svc.pause(user.tenant_id, run_id)
    except WorkflowNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return WorkflowRunResponse.model_validate(run)


@router.post("/{run_id}/resume", response_model=WorkflowRunResponse)
async def resume_run(
    run_id: str,
    svc: WorkflowService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> WorkflowRunResponse:
    try:
        run = await svc.resume(user.tenant_id, run_id)
    except WorkflowNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return WorkflowRunResponse.model_validate(run)


@router.post("/{run_id}/cancel", response_model=WorkflowRunResponse)
async def cancel_run(
    run_id: str,
    svc: WorkflowService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> WorkflowRunResponse:
    try:
        run = await svc.cancel(user.tenant_id, run_id)
    except WorkflowNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return WorkflowRunResponse.model_validate(run)


@router.post("/{run_id}/steps", response_model=WorkflowStepResponse, status_code=status.HTTP_201_CREATED)
async def add_step(
    run_id: str,
    body: WorkflowStepCreate,
    svc: WorkflowService = Depends(get_service),
    _user: CurrentUser = Depends(get_current_user),
) -> WorkflowStepResponse:
    step = await svc.add_step(run_id, body)
    return WorkflowStepResponse.model_validate(step)


@router.get("/{run_id}/steps", response_model=list[WorkflowStepResponse])
async def list_steps(
    run_id: str,
    svc: WorkflowService = Depends(get_service),
    _user: CurrentUser = Depends(get_current_user),
) -> list[WorkflowStepResponse]:
    steps = await svc.list_steps(run_id)
    return [WorkflowStepResponse.model_validate(s) for s in steps]


@router.post("/{run_id}/approvals/{approval_id}/resolve", response_model=ApprovalResponse)
async def resolve_approval(
    run_id: str,
    approval_id: str,
    body: ApprovalResolve,
    svc: WorkflowService = Depends(get_service),
    user: CurrentUser = Depends(get_current_user),
) -> ApprovalResponse:
    try:
        approval = await svc.resolve_approval(user.tenant_id, run_id, approval_id, body, resolved_by=user.user_id)
    except WorkflowNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return ApprovalResponse.model_validate(approval)
