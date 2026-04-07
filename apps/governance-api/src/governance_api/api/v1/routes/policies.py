from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.database import get_db
from governance_api.schemas.common import MessageResponse
from governance_api.schemas.policy import PolicyBundleCreate, PolicyBundleResponse, PolicyBundleUpdate
from governance_api.services.policy_service import PolicyNotFound, PolicyService

router = APIRouter(prefix="/policies", tags=["policies"])


def get_service(db: AsyncSession = Depends(get_db)) -> PolicyService:
    return PolicyService(db)


@router.post("", response_model=PolicyBundleResponse, status_code=status.HTTP_201_CREATED)
async def create_policy(
    tenant_id: str,
    body: PolicyBundleCreate,
    svc: PolicyService = Depends(get_service),
) -> PolicyBundleResponse:
    bundle = await svc.create(tenant_id, body)
    return PolicyBundleResponse.model_validate(bundle)


@router.get("", response_model=list[PolicyBundleResponse])
async def list_policies(
    tenant_id: str,
    skip: int = 0,
    limit: int = 50,
    svc: PolicyService = Depends(get_service),
) -> list[PolicyBundleResponse]:
    bundles = await svc.list(tenant_id, skip, limit)
    return [PolicyBundleResponse.model_validate(b) for b in bundles]


@router.get("/{bundle_id}", response_model=PolicyBundleResponse)
async def get_policy(
    tenant_id: str,
    bundle_id: str,
    svc: PolicyService = Depends(get_service),
) -> PolicyBundleResponse:
    try:
        bundle = await svc.get(tenant_id, bundle_id)
    except PolicyNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return PolicyBundleResponse.model_validate(bundle)


@router.patch("/{bundle_id}", response_model=PolicyBundleResponse)
async def update_policy(
    tenant_id: str,
    bundle_id: str,
    body: PolicyBundleUpdate,
    svc: PolicyService = Depends(get_service),
) -> PolicyBundleResponse:
    try:
        bundle = await svc.update(tenant_id, bundle_id, body)
    except PolicyNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return PolicyBundleResponse.model_validate(bundle)


@router.delete("/{bundle_id}", response_model=MessageResponse)
async def delete_policy(
    tenant_id: str,
    bundle_id: str,
    svc: PolicyService = Depends(get_service),
) -> MessageResponse:
    try:
        await svc.delete(tenant_id, bundle_id)
    except PolicyNotFound as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
    return MessageResponse(message="Policy bundle deleted")
