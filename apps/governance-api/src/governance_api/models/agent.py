import uuid
from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from governance_api.database import Base


class AgentStatus(str, Enum):
    active = "active"
    suspended = "suspended"
    terminated = "terminated"


class RiskTier(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class Agent(Base):
    """Registered AI agent tracked by the governance layer."""

    __tablename__ = "agents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Model / provider details
    model_provider: Mapped[str | None] = mapped_column(String(100), nullable=True)  # e.g. "anthropic"
    model_name: Mapped[str | None] = mapped_column(String(100), nullable=True)      # e.g. "claude-opus-4-6"

    status: Mapped[str] = mapped_column(String(50), default=AgentStatus.active, nullable=False)
    risk_tier: Mapped[str] = mapped_column(String(50), default=RiskTier.medium, nullable=False)

    # JSON list of tool IDs the agent is permitted to invoke
    allowed_tool_ids: Mapped[list | None] = mapped_column(JSON, default=list, nullable=True)

    # Arbitrary agent metadata (owner, team, purpose, etc.)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSON, default=dict, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="agents")  # type: ignore[name-defined]  # noqa: F821
    workflow_runs: Mapped[list["WorkflowRun"]] = relationship("WorkflowRun", back_populates="agent", lazy="selectin")  # type: ignore[name-defined]  # noqa: F821

    def __repr__(self) -> str:
        return f"<Agent id={self.id!r} name={self.name!r} status={self.status!r}>"
