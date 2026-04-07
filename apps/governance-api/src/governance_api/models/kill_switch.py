import uuid
from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from governance_api.database import Base


class KillSwitchScope(str, Enum):
    global_ = "global"   # Blocks all tool execution for all tenants
    tenant = "tenant"    # Blocks all tool execution within a tenant
    agent = "agent"      # Blocks a single agent


class KillSwitch(Base):
    """
    Kill switch record.

    Requirements per CLAUDE.md:
      1. Update agent state
      2. Propagate kill event
      3. Cancel workflows
      4. Block tool execution
      5. Log audit + incident

    Steps 2-5 are handled by the kill switch service; this model stores the state.
    """

    __tablename__ = "kill_switches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)

    scope: Mapped[str] = mapped_column(String(50), nullable=False)

    # For scope=tenant: target_id = tenant_id
    # For scope=agent:  target_id = agent_id
    # For scope=global: target_id = None
    target_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    activated_by: Mapped[str] = mapped_column(String(255), nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    activated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    deactivated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<KillSwitch id={self.id!r} scope={self.scope!r} active={self.is_active!r}>"
