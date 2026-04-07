import uuid
from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from governance_api.database import Base


class WorkflowStatus(str, Enum):
    queued = "queued"
    running = "running"
    waiting_approval = "waiting_approval"
    paused = "paused"
    cancelled = "cancelled"
    failed = "failed"
    completed = "completed"
    killed = "killed"


class StepType(str, Enum):
    model_inference = "model_inference"
    tool_call = "tool_call"
    policy_check = "policy_check"
    approval_wait = "approval_wait"
    result_scan = "result_scan"


class StepStatus(str, Enum):
    pending = "pending"
    running = "running"
    approved = "approved"
    denied = "denied"
    completed = "completed"
    failed = "failed"
    skipped = "skipped"


class ApprovalStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"
    timed_out = "timed_out"


class WorkflowRun(Base):
    """A single end-to-end execution run for an agent."""

    __tablename__ = "workflow_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(36), ForeignKey("tenants.id"), nullable=False)
    agent_id: Mapped[str] = mapped_column(String(36), ForeignKey("agents.id"), nullable=False)

    # Optional Temporal workflow ID if backed by Temporal
    temporal_workflow_id: Mapped[str | None] = mapped_column(String(255), nullable=True)

    status: Mapped[str] = mapped_column(String(50), default=WorkflowStatus.queued, nullable=False)

    # Initial user prompt / trigger
    trigger: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    agent: Mapped["Agent"] = relationship("Agent", back_populates="workflow_runs")  # type: ignore[name-defined]  # noqa: F821
    steps: Mapped[list["WorkflowStep"]] = relationship("WorkflowStep", back_populates="run", order_by="WorkflowStep.created_at")
    approvals: Mapped[list["Approval"]] = relationship("Approval", back_populates="run")

    def __repr__(self) -> str:
        return f"<WorkflowRun id={self.id!r} agent={self.agent_id!r} status={self.status!r}>"


class WorkflowStep(Base):
    """Individual step within a workflow run (tool call, policy check, approval, etc.)."""

    __tablename__ = "workflow_steps"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    run_id: Mapped[str] = mapped_column(String(36), ForeignKey("workflow_runs.id"), nullable=False)

    step_type: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default=StepStatus.pending, nullable=False)

    tool_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    input_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    output_data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped["WorkflowRun"] = relationship("WorkflowRun", back_populates="steps")

    def __repr__(self) -> str:
        return f"<WorkflowStep id={self.id!r} type={self.step_type!r} status={self.status!r}>"


class Approval(Base):
    """Human approval request for an escalated workflow step."""

    __tablename__ = "approvals"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    run_id: Mapped[str] = mapped_column(String(36), ForeignKey("workflow_runs.id"), nullable=False)
    step_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("workflow_steps.id"), nullable=True)

    # Who the request was sent to
    requested_for_role: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # Who actually acted on it
    approved_by: Mapped[str | None] = mapped_column(String(255), nullable=True)

    status: Mapped[str] = mapped_column(String(50), default=ApprovalStatus.pending, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    context: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    run: Mapped["WorkflowRun"] = relationship("WorkflowRun", back_populates="approvals")

    def __repr__(self) -> str:
        return f"<Approval id={self.id!r} status={self.status!r} run={self.run_id!r}>"
