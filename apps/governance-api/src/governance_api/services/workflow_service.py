from __future__ import annotations

"""Workflow run lifecycle service."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.models.workflow import (
    Approval,
    ApprovalStatus,
    WorkflowRun,
    WorkflowStatus,
    WorkflowStep,
)
from governance_api.schemas.workflow import ApprovalResolve, WorkflowRunCreate, WorkflowStepCreate


class WorkflowNotFound(Exception):
    pass


class WorkflowService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, tenant_id: str, data: WorkflowRunCreate) -> WorkflowRun:
        run = WorkflowRun(
            tenant_id=tenant_id,
            agent_id=data.agent_id,
            status=WorkflowStatus.queued,
            trigger=data.trigger,
        )
        self.db.add(run)
        await self.db.flush()
        await self.db.refresh(run)
        return run

    async def get(self, tenant_id: str, run_id: str) -> WorkflowRun:
        result = await self.db.execute(
            select(WorkflowRun).where(WorkflowRun.id == run_id, WorkflowRun.tenant_id == tenant_id)
        )
        run = result.scalar_one_or_none()
        if run is None:
            raise WorkflowNotFound(f"WorkflowRun {run_id!r} not found")
        return run

    async def list(self, tenant_id: str, agent_id: str | None = None, skip: int = 0, limit: int = 50) -> list[WorkflowRun]:
        query = select(WorkflowRun).where(WorkflowRun.tenant_id == tenant_id)
        if agent_id:
            query = query.where(WorkflowRun.agent_id == agent_id)
        query = query.order_by(WorkflowRun.created_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def start(self, tenant_id: str, run_id: str) -> WorkflowRun:
        run = await self.get(tenant_id, run_id)
        run.status = WorkflowStatus.running
        run.started_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(run)
        return run

    async def pause(self, tenant_id: str, run_id: str) -> WorkflowRun:
        run = await self.get(tenant_id, run_id)
        run.status = WorkflowStatus.paused
        await self.db.flush()
        await self.db.refresh(run)
        return run

    async def resume(self, tenant_id: str, run_id: str) -> WorkflowRun:
        run = await self.get(tenant_id, run_id)
        run.status = WorkflowStatus.running
        await self.db.flush()
        await self.db.refresh(run)
        return run

    async def cancel(self, tenant_id: str, run_id: str) -> WorkflowRun:
        run = await self.get(tenant_id, run_id)
        run.status = WorkflowStatus.cancelled
        run.ended_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(run)
        return run

    async def add_step(self, run_id: str, data: WorkflowStepCreate) -> WorkflowStep:
        step = WorkflowStep(
            run_id=run_id,
            step_type=data.step_type,
            tool_name=data.tool_name,
            input_data=data.input_data,
        )
        self.db.add(step)
        await self.db.flush()
        await self.db.refresh(step)
        return step

    async def list_steps(self, run_id: str) -> list[WorkflowStep]:
        result = await self.db.execute(
            select(WorkflowStep).where(WorkflowStep.run_id == run_id).order_by(WorkflowStep.created_at)
        )
        return list(result.scalars().all())

    async def resolve_approval(
        self,
        tenant_id: str,
        run_id: str,
        approval_id: str,
        data: ApprovalResolve,
        resolved_by: str,
    ) -> Approval:
        result = await self.db.execute(
            select(Approval).where(Approval.id == approval_id, Approval.run_id == run_id)
        )
        approval = result.scalar_one_or_none()
        if approval is None:
            raise WorkflowNotFound(f"Approval {approval_id!r} not found")

        approval.status = data.action
        approval.approved_by = resolved_by
        approval.reason = data.reason
        approval.resolved_at = datetime.now(timezone.utc)
        await self.db.flush()

        # If approved, unblock the workflow run
        if data.action == ApprovalStatus.approved:
            run = await self.get(tenant_id, run_id)
            if run.status == WorkflowStatus.waiting_approval:
                run.status = WorkflowStatus.running

        await self.db.refresh(approval)
        return approval
