from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


PolicyAction = Literal["allow", "deny", "escalate", "redact"]


class PolicyRule(BaseModel):
    """A single rule within a policy bundle."""

    id: str = Field(..., description="Unique rule identifier")
    description: str | None = None
    # Conditions matched against the request context.
    # Key = field name (e.g. "tool_name", "agent_risk_tier"), value = matcher dict.
    conditions: dict = Field(default_factory=dict)
    action: PolicyAction
    priority: int = Field(default=100, ge=0)


class PolicyBundleCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    rules: list[PolicyRule] = Field(default_factory=list)
    priority: int = Field(default=100, ge=0)


class PolicyBundleUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None
    rules: list[PolicyRule] | None = None
    priority: int | None = Field(None, ge=0)
    is_active: bool | None = None


class PolicyBundleResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    tenant_id: str
    name: str
    description: str | None
    rules: list
    priority: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PolicyDecisionResponse(BaseModel):
    model_config = {"from_attributes": True}

    id: str
    bundle_id: str | None
    workflow_run_id: str | None
    agent_id: str
    tool_name: str
    action: str
    matched_rule_id: str | None
    context: dict | None
    decided_at: datetime
