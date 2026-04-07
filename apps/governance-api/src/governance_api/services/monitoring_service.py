from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.models.agent import Agent, AgentStatus
from governance_api.models.audit import AuditEvent
from governance_api.models.kill_switch import KillSwitch
from governance_api.models.policy import PolicyDecision
from governance_api.schemas.monitoring import (
    AgentControlState,
    MetricCount,
    MonitoringOverviewResponse,
    RecentEvent,
)


class MonitoringService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def overview(self, tenant_id: str, window_hours: int = 24) -> MonitoringOverviewResponse:
        since = datetime.now(timezone.utc) - timedelta(hours=window_hours)

        agents = await self._list_agents(tenant_id)
        active_switches = await self._active_kill_switches(tenant_id)
        events = await self._recent_events(tenant_id, since)
        decisions = await self._recent_decisions(since, [a.id for a in agents])

        decision_counts = Counter(d.action for d in decisions)
        tool_touches = Counter(
            (ev.event_data or {}).get("tool_name")
            for ev in events
            if (ev.event_data or {}).get("tool_name")
        )

        data_access = Counter()
        for ev in events:
            payload = ev.event_data or {}
            for tag in payload.get("data_access", []):
                data_access[tag] += 1

        blocked_agent_ids = self._blocked_agents_from_switches(active_switches, agents)
        control_states = [
            AgentControlState(
                agent_id=agent.id,
                agent_name=agent.name,
                status=agent.status,
                sandbox_mode=bool((agent.metadata_ or {}).get("sandbox_mode")),
                blocked_by_kill_switch=agent.id in blocked_agent_ids,
            )
            for agent in agents
        ]

        recent = [
            RecentEvent(
                event_type=ev.event_type,
                agent_id=ev.agent_id,
                tool_name=(ev.event_data or {}).get("tool_name"),
                decision=(ev.event_data or {}).get("decision"),
                occurred_at=ev.occurred_at.isoformat(),
            )
            for ev in events[:20]
        ]

        return MonitoringOverviewResponse(
            tenant_id=tenant_id,
            window_hours=window_hours,
            total_agents=len(agents),
            active_agents=sum(1 for a in agents if a.status == AgentStatus.active),
            suspended_agents=sum(1 for a in agents if a.status == AgentStatus.suspended),
            terminated_agents=sum(1 for a in agents if a.status == AgentStatus.terminated),
            sandboxed_agents=sum(1 for a in agents if bool((a.metadata_ or {}).get("sandbox_mode"))),
            decisions=[MetricCount(key=k, count=v) for k, v in decision_counts.most_common()],
            tool_touches=[MetricCount(key=k, count=v) for k, v in tool_touches.most_common(10)],
            data_access=[MetricCount(key=k, count=v) for k, v in data_access.most_common(10)],
            controls=control_states,
            recent_events=recent,
        )

    async def _list_agents(self, tenant_id: str) -> list[Agent]:
        result = await self.db.execute(select(Agent).where(Agent.tenant_id == tenant_id))
        return list(result.scalars().all())

    async def _active_kill_switches(self, tenant_id: str) -> list[KillSwitch]:
        result = await self.db.execute(
            select(KillSwitch).where(
                KillSwitch.tenant_id == tenant_id,
                KillSwitch.is_active.is_(True),
            )
        )
        return list(result.scalars().all())

    async def _recent_events(self, tenant_id: str, since: datetime) -> list[AuditEvent]:
        result = await self.db.execute(
            select(AuditEvent)
            .where(
                AuditEvent.tenant_id == tenant_id,
                AuditEvent.occurred_at >= since,
            )
            .order_by(AuditEvent.occurred_at.desc())
        )
        return list(result.scalars().all())

    async def _recent_decisions(self, since: datetime, agent_ids: list[str]) -> list[PolicyDecision]:
        if not agent_ids:
            return []
        result = await self.db.execute(
            select(PolicyDecision)
            .where(
                PolicyDecision.decided_at >= since,
                PolicyDecision.agent_id.in_(agent_ids),
            )
            .order_by(PolicyDecision.decided_at.desc())
        )
        return list(result.scalars().all())

    def _blocked_agents_from_switches(self, switches: list[KillSwitch], agents: list[Agent]) -> set[str]:
        blocked: set[str] = set()
        for sw in switches:
            if sw.scope in ("global", "tenant"):
                blocked.update(a.id for a in agents)
            elif sw.scope == "agent" and sw.target_id:
                blocked.add(sw.target_id)
        return blocked
