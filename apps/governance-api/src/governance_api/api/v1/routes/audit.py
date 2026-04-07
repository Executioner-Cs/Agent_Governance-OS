from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.database import get_db
from governance_api.schemas.audit import AuditEventResponse, IncidentCreate, IncidentResponse
from governance_api.services.audit_service import AuditService

router = APIRouter(prefix="/audit", tags=["audit"])


def get_service(db: AsyncSession = Depends(get_db)) -> AuditService:
    return AuditService(db)


@router.get("/events", response_model=list[AuditEventResponse])
async def list_events(
    tenant_id: str,
    agent_id: str | None = None,
    workflow_run_id: str | None = None,
    event_type: str | None = None,
    skip: int = 0,
    limit: int = 100,
    svc: AuditService = Depends(get_service),
) -> list[AuditEventResponse]:
    events = await svc.list(tenant_id, agent_id, workflow_run_id, event_type, skip, limit)
    return [AuditEventResponse.model_validate(e) for e in events]


@router.get("/incidents", response_model=list[IncidentResponse])
async def list_incidents(
    tenant_id: str,
    skip: int = 0,
    limit: int = 50,
    svc: AuditService = Depends(get_service),
) -> list[IncidentResponse]:
    incidents = await svc.list_incidents(tenant_id, skip, limit)
    return [IncidentResponse.model_validate(i) for i in incidents]


@router.post("/incidents", response_model=IncidentResponse, status_code=201)
async def create_incident(
    tenant_id: str,
    body: IncidentCreate,
    svc: AuditService = Depends(get_service),
) -> IncidentResponse:
    incident = await svc.create_incident(tenant_id, body)
    return IncidentResponse.model_validate(incident)
