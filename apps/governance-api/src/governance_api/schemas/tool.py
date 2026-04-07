from datetime import datetime

from pydantic import BaseModel, Field


class ToolCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    endpoint: str | None = None
    input_schema: dict | None = None
    output_schema: dict | None = None


class ToolUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    endpoint: str | None = None
    input_schema: dict | None = None
    output_schema: dict | None = None
    is_active: bool | None = None


class ToolResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    tenant_id: str
    name: str
    description: str | None
    endpoint: str | None
    input_schema: dict | None
    output_schema: dict | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ToolBindingCreate(BaseModel):
    agent_id: str
    tool_id: str
    config: dict | None = None


class ToolBindingResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    agent_id: str
    tool_id: str
    config: dict | None
    is_active: bool
    created_at: datetime
