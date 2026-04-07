from datetime import datetime

from pydantic import BaseModel, Field


class AuditEventResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    tenant_id: str
    agent_id: str | None
    workflow_run_id: str | None
    user_id: str | None
    event_type: str
    event_data: dict | None
    prev_hash: str | None
    entry_hash: str
    occurred_at: datetime


class IncidentCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    description: str | None = None
    severity: str = "high"
    agent_id: str | None = None
    workflow_run_id: str | None = None
    context: dict | None = None


class IncidentResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    tenant_id: str
    title: str
    description: str | None
    severity: str
    status: str
    agent_id: str | None
    workflow_run_id: str | None
    context: dict | None
    created_at: datetime
    resolved_at: datetime | None


class KillSwitchCreate(BaseModel):
    scope: str = Field(..., description="global | tenant | agent")
    target_id: str | None = Field(None, description="agent_id for scope=agent; None for global/tenant")
    reason: str | None = None


class KillSwitchResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    tenant_id: str
    scope: str
    target_id: str | None
    reason: str | None
    activated_by: str
    is_active: bool
    activated_at: datetime
    deactivated_at: datetime | None
