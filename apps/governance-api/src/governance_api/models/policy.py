import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from governance_api.database import Base


class PolicyBundle(Base):
    """
    A named set of policy rules evaluated against tool call requests.

    Rules are stored as a JSON list of rule objects:
      [
        {
          "id": "block-pii-tools",
          "description": "...",
          "conditions": {"tool_name": {"in": ["email_send", "crm_update"]}},
          "action": "escalate",
          "priority": 10
        },
        ...
      ]

    Supported actions: allow | deny | escalate | redact
    Rules are evaluated in ascending priority order (lower = higher priority).
    """

    __tablename__ = "policy_bundles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Ordered list of rule objects (see docstring)
    rules: Mapped[list] = mapped_column(JSON, default=list, nullable=False)

    # Bundles with lower priority numbers are evaluated first
    priority: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationship to policy decisions
    decisions: Mapped[list["PolicyDecision"]] = relationship("PolicyDecision", back_populates="bundle")

    def __repr__(self) -> str:
        return f"<PolicyBundle id={self.id!r} name={self.name!r} priority={self.priority!r}>"


class PolicyDecision(Base):
    """Record of a policy decision made at runtime."""

    __tablename__ = "policy_decisions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    bundle_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("policy_bundles.id"), nullable=True)
    workflow_run_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), nullable=False)

    tool_name: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(50), nullable=False)  # allow | deny | escalate | redact
    matched_rule_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    context: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    bundle: Mapped["PolicyBundle | None"] = relationship("PolicyBundle", back_populates="decisions")

    def __repr__(self) -> str:
        return f"<PolicyDecision id={self.id!r} action={self.action!r} tool={self.tool_name!r}>"
