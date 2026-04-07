import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from governance_api.database import Base


class Tool(Base):
    """An external capability registered in the tool registry."""

    __tablename__ = "tools"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Adapter endpoint (internal service URL)
    endpoint: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # JSON Schema for input/output validation
    input_schema: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    output_schema: Mapped[dict | None] = mapped_column(JSON, nullable=True)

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

    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="tools")  # type: ignore[name-defined]  # noqa: F821
    bindings: Mapped[list["ToolBinding"]] = relationship("ToolBinding", back_populates="tool")

    def __repr__(self) -> str:
        return f"<Tool id={self.id!r} name={self.name!r}>"


class ToolBinding(Base):
    """Explicit binding between an agent and a tool, with optional config overrides."""

    __tablename__ = "tool_bindings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), nullable=False)
    tool_id: Mapped[str] = mapped_column(String(36), ForeignKey("tools.id"), nullable=False)

    # Optional binding-level config (e.g. rate limits, allowed operations)
    config: Mapped[dict | None] = mapped_column(JSON, default=dict, nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    tool: Mapped["Tool"] = relationship("Tool", back_populates="bindings")

    def __repr__(self) -> str:
        return f"<ToolBinding agent={self.agent_id!r} tool={self.tool_id!r}>"
