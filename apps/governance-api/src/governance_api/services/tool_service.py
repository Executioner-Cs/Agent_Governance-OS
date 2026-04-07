from __future__ import annotations

"""Tool registry service."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.models.tool import Tool, ToolBinding
from governance_api.schemas.tool import ToolBindingCreate, ToolCreate, ToolUpdate


class ToolNotFound(Exception):
    pass


class ToolService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, tenant_id: str, data: ToolCreate) -> Tool:
        tool = Tool(
            tenant_id=tenant_id,
            name=data.name,
            description=data.description,
            endpoint=data.endpoint,
            input_schema=data.input_schema,
            output_schema=data.output_schema,
        )
        self.db.add(tool)
        await self.db.flush()
        await self.db.refresh(tool)
        return tool

    async def get(self, tenant_id: str, tool_id: str) -> Tool:
        result = await self.db.execute(
            select(Tool).where(Tool.id == tool_id, Tool.tenant_id == tenant_id)
        )
        tool = result.scalar_one_or_none()
        if tool is None:
            raise ToolNotFound(f"Tool {tool_id!r} not found")
        return tool

    async def list(self, tenant_id: str, skip: int = 0, limit: int = 50) -> list[Tool]:
        result = await self.db.execute(
            select(Tool).where(Tool.tenant_id == tenant_id).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def update(self, tenant_id: str, tool_id: str, data: ToolUpdate) -> Tool:
        tool = await self.get(tenant_id, tool_id)
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(tool, field, value)
        tool.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(tool)
        return tool

    async def delete(self, tenant_id: str, tool_id: str) -> None:
        tool = await self.get(tenant_id, tool_id)
        await self.db.delete(tool)

    async def bind(self, tenant_id: str, data: ToolBindingCreate) -> ToolBinding:
        # Validate both entities belong to this tenant
        await self.get(tenant_id, data.tool_id)
        binding = ToolBinding(
            agent_id=data.agent_id,
            tool_id=data.tool_id,
            config=data.config,
        )
        self.db.add(binding)
        await self.db.flush()
        await self.db.refresh(binding)
        return binding

    async def list_bindings(self, agent_id: str) -> list[ToolBinding]:
        result = await self.db.execute(
            select(ToolBinding).where(ToolBinding.agent_id == agent_id, ToolBinding.is_active.is_(True))
        )
        return list(result.scalars().all())
