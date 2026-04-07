from __future__ import annotations

"""Kill switch service.

Requirements per CLAUDE.md:
  1. Update agent state
  2. Propagate kill event
  3. Cancel workflows
  4. Block tool execution
  5. Log audit + incident
"""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.models.agent import Agent, AgentStatus
from governance_api.models.kill_switch import KillSwitch, KillSwitchScope
from governance_api.models.workflow import WorkflowRun, WorkflowStatus
from governance_api.schemas.audit import IncidentCreate, KillSwitchCreate
from governance_api.services.audit_service import AuditService


class KillSwitchService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.audit = AuditService(db)

    async def activate(
        self,
        tenant_id: str,
        data: KillSwitchCreate,
        activated_by: str,
    ) -> KillSwitch:
        """Activate a kill switch and run all required side effects."""
        switch = KillSwitch(
            tenant_id=tenant_id,
            scope=data.scope,
            target_id=data.target_id,
            reason=data.reason,
            activated_by=activated_by,
            is_active=True,
        )
        self.db.add(switch)
        await self.db.flush()

        # 1. Update agent state
        await self._suspend_agents(tenant_id, data)

        # 2+3. Cancel active workflows
        await self._kill_workflows(tenant_id, data)

        # 4. (Blocking is enforced at query time in is_blocked())

        # 5. Log audit + create incident
        await self.audit.log(
            tenant_id=tenant_id,
            event_type="kill_switch.activated",
            event_data={
                "scope": data.scope,
                "target_id": data.target_id,
                "reason": data.reason,
                "activated_by": activated_by,
                "kill_switch_id": switch.id,
            },
        )
        await self.audit.create_incident(
            tenant_id=tenant_id,
            data=IncidentCreate(
                title=f"Kill switch activated (scope={data.scope})",
                description=data.reason,
                severity="critical",
                agent_id=data.target_id if data.scope == KillSwitchScope.agent else None,
                context={"kill_switch_id": switch.id, "activated_by": activated_by},
            ),
        )

        await self.db.refresh(switch)
        return switch

    async def deactivate(self, tenant_id: str, switch_id: str, deactivated_by: str) -> KillSwitch:
        result = await self.db.execute(
            select(KillSwitch).where(
                KillSwitch.id == switch_id,
                KillSwitch.tenant_id == tenant_id,
            )
        )
        switch = result.scalar_one_or_none()
        if switch is None:
            raise ValueError(f"KillSwitch {switch_id!r} not found")

        switch.is_active = False
        switch.deactivated_at = datetime.now(timezone.utc)
        await self.db.flush()

        await self.audit.log(
            tenant_id=tenant_id,
            event_type="kill_switch.deactivated",
            event_data={"kill_switch_id": switch_id, "deactivated_by": deactivated_by},
        )
        await self.db.refresh(switch)
        return switch

    async def is_blocked(self, tenant_id: str, agent_id: str) -> bool:
        """Return True if any active kill switch blocks this agent's tool calls."""
        result = await self.db.execute(
            select(KillSwitch).where(
                KillSwitch.tenant_id == tenant_id,
                KillSwitch.is_active.is_(True),
            )
        )
        switches = result.scalars().all()
        for sw in switches:
            if sw.scope == KillSwitchScope.global_:
                return True
            if sw.scope == KillSwitchScope.tenant:
                return True
            if sw.scope == KillSwitchScope.agent and sw.target_id == agent_id:
                return True
        return False

    async def list(self, tenant_id: str, active_only: bool = True) -> list[KillSwitch]:
        query = select(KillSwitch).where(KillSwitch.tenant_id == tenant_id)
        if active_only:
            query = query.where(KillSwitch.is_active.is_(True))
        result = await self.db.execute(query)
        return list(result.scalars().all())

    # ---- Internal helpers ---------------------------------------------------

    async def _suspend_agents(self, tenant_id: str, data: KillSwitchCreate) -> None:
        if data.scope in (KillSwitchScope.global_, KillSwitchScope.tenant):
            result = await self.db.execute(
                select(Agent).where(
                    Agent.tenant_id == tenant_id,
                    Agent.status == AgentStatus.active,
                )
            )
            for agent in result.scalars().all():
                agent.status = AgentStatus.suspended
                agent.updated_at = datetime.now(timezone.utc)
        elif data.scope == KillSwitchScope.agent and data.target_id:
            result = await self.db.execute(
                select(Agent).where(Agent.id == data.target_id, Agent.tenant_id == tenant_id)
            )
            agent = result.scalar_one_or_none()
            if agent:
                agent.status = AgentStatus.suspended
                agent.updated_at = datetime.now(timezone.utc)

    async def _kill_workflows(self, tenant_id: str, data: KillSwitchCreate) -> None:
        active_statuses = [WorkflowStatus.queued, WorkflowStatus.running, WorkflowStatus.waiting_approval]
        query = select(WorkflowRun).where(
            WorkflowRun.tenant_id == tenant_id,
            WorkflowRun.status.in_(active_statuses),
        )
        if data.scope == KillSwitchScope.agent and data.target_id:
            query = query.where(WorkflowRun.agent_id == data.target_id)

        result = await self.db.execute(query)
        now = datetime.now(timezone.utc)
        for run in result.scalars().all():
            run.status = WorkflowStatus.killed
            run.ended_at = now
