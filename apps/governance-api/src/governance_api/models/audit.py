import hashlib
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from governance_api.database import Base


class AuditEvent(Base):
    """
    Immutable audit log entry.

    Integrity is enforced via a hash chain:
      hash = SHA-256(prev_hash + event_type + str(event_data) + timestamp)

    Audit != trace:
      - Audit: immutable evidence trail (who did what, policy decisions, approvals)
      - Trace: runtime execution path (latency, spans, tool call flows)
    """

    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)

    # Optional linkage
    agent_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    workflow_run_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    event_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Hash chain for tamper detection
    prev_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    entry_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    @staticmethod
    def compute_hash(prev_hash: str | None, event_type: str, event_data: dict | None, occurred_at: datetime) -> str:
        payload = f"{prev_hash or ''}{event_type}{str(event_data)}{occurred_at.isoformat()}"
        return hashlib.sha256(payload.encode()).hexdigest()

    def __repr__(self) -> str:
        return f"<AuditEvent id={self.id!r} type={self.event_type!r}>"


class Incident(Base):
    """
    High-severity event requiring investigation (e.g. kill switch activation,
    policy violation, suspicious workflow).
    """

    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(50), default="high", nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="open", nullable=False)

    # Related entities
    agent_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    workflow_run_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    context: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<Incident id={self.id!r} title={self.title!r} severity={self.severity!r}>"
