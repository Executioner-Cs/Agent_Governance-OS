from datetime import datetime

from pydantic import BaseModel, Field

from governance_api.models.workflow import ApprovalStatus, WorkflowStatus


class WorkflowRunCreate(BaseModel):
    agent_id: str
    trigger: dict | None = None


class WorkflowRunResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    tenant_id: str
    agent_id: str
    temporal_workflow_id: str | None
    status: WorkflowStatus
    trigger: dict | None
    started_at: datetime | None
    ended_at: datetime | None
    created_at: datetime


class WorkflowStepCreate(BaseModel):
    step_type: str
    tool_name: str | None = None
    input_data: dict | None = None


class WorkflowStepResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    run_id: str
    step_type: str
    status: str
    tool_name: str | None
    input_data: dict | None
    output_data: dict | None
    error: str | None
    created_at: datetime
    completed_at: datetime | None


class ApprovalResolve(BaseModel):
    action: ApprovalStatus = Field(..., description="approved | rejected")
    reason: str | None = None


class ApprovalResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    run_id: str
    step_id: str | None
    requested_for_role: str | None
    approved_by: str | None
    status: ApprovalStatus
    reason: str | None
    context: dict | None
    created_at: datetime
    resolved_at: datetime | None
