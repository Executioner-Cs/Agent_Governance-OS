from __future__ import annotations

"""Agent registry service — manages agent lifecycle."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.models.agent import Agent, AgentStatus
from governance_api.schemas.agent import AgentCreate, AgentUpdate


class AgentNotFound(Exception):
    pass


class AgentService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, tenant_id: str, data: AgentCreate) -> Agent:
        agent = Agent(
            tenant_id=tenant_id,
            name=data.name,
            description=data.description,
            model_provider=data.model_provider,
            model_name=data.model_name,
            risk_tier=data.risk_tier,
            allowed_tool_ids=data.allowed_tool_ids,
            metadata_=data.metadata_,
        )
        self.db.add(agent)
        await self.db.flush()
        await self.db.refresh(agent)
        return agent

    async def get(self, tenant_id: str, agent_id: str) -> Agent:
        result = await self.db.execute(
            select(Agent).where(Agent.id == agent_id, Agent.tenant_id == tenant_id)
        )
        agent = result.scalar_one_or_none()
        if agent is None:
            raise AgentNotFound(f"Agent {agent_id!r} not found")
        return agent

    async def list(self, tenant_id: str, skip: int = 0, limit: int = 50) -> list[Agent]:
        result = await self.db.execute(
            select(Agent).where(Agent.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def update(self, tenant_id: str, agent_id: str, data: AgentUpdate) -> Agent:
        agent = await self.get(tenant_id, agent_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(agent, field, value)
        agent.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(agent)
        return agent

    async def delete(self, tenant_id: str, agent_id: str) -> None:
        agent = await self.get(tenant_id, agent_id)
        await self.db.delete(agent)

    async def suspend(self, tenant_id: str, agent_id: str) -> Agent:
        agent = await self.get(tenant_id, agent_id)
        agent.status = AgentStatus.suspended
        agent.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(agent)
        return agent

    async def terminate(self, tenant_id: str, agent_id: str) -> Agent:
        agent = await self.get(tenant_id, agent_id)
        agent.status = AgentStatus.terminated
        agent.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(agent)
        return agent

    async def set_sandbox_mode(
        self,
        tenant_id: str,
        agent_id: str,
        enabled: bool,
        reason: str | None = None,
    ) -> Agent:
        agent = await self.get(tenant_id, agent_id)
        metadata = dict(agent.metadata_ or {})
        metadata["sandbox_mode"] = enabled
        if reason:
            metadata["sandbox_reason"] = reason
        agent.metadata_ = metadata
        agent.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(agent)
        return agent
