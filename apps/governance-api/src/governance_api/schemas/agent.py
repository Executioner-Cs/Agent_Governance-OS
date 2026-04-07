from datetime import datetime

from pydantic import BaseModel, Field

from governance_api.models.agent import AgentStatus, RiskTier


class AgentCreate(BaseModel):
    model_config = {"populate_by_name": True}

    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    model_provider: str | None = None
    model_name: str | None = None
    risk_tier: RiskTier = RiskTier.medium
    allowed_tool_ids: list[str] = Field(default_factory=list)
    # Accept "metadata" in JSON body but store as metadata_
    metadata_: dict | None = Field(None, validation_alias="metadata")


class AgentUpdate(BaseModel):
    model_config = {"populate_by_name": True}

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    model_provider: str | None = None
    model_name: str | None = None
    status: AgentStatus | None = None
    risk_tier: RiskTier | None = None
    allowed_tool_ids: list[str] | None = None
    metadata_: dict | None = Field(None, validation_alias="metadata")


class AgentResponse(BaseModel):
    # from_attributes=True — read from ORM model attributes
    # metadata_ maps to the Agent.metadata_ column (Python attr), NOT Agent.metadata (MetaData)
    model_config = {"from_attributes": True, "populate_by_name": True}

    id: str
    tenant_id: str
    name: str
    description: str | None
    model_provider: str | None
    model_name: str | None
    status: AgentStatus
    risk_tier: RiskTier
    allowed_tool_ids: list | None
    metadata_: dict | None = None
    created_at: datetime
    updated_at: datetime
