"""Audit log service — append-only, hash-chained entries."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from governance_api.models.audit import AuditEvent, Incident
from governance_api.schemas.audit import IncidentCreate


class AuditService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def log(
        self,
        tenant_id: str,
        event_type: str,
        event_data: dict | None = None,
        agent_id: str | None = None,
        workflow_run_id: str | None = None,
        user_id: str | None = None,
    ) -> AuditEvent:
        """Append an immutable audit event with hash-chain integrity."""
        # Fetch the previous entry hash for this tenant (last inserted)
        result = await self.db.execute(
            select(AuditEvent)
            .where(AuditEvent.tenant_id == tenant_id)
            .order_by(AuditEvent.occurred_at.desc())
            .limit(1)
        )
        prev = result.scalar_one_or_none()
        prev_hash = prev.entry_hash if prev else None

        occurred_at = datetime.now(timezone.utc)
        entry_hash = AuditEvent.compute_hash(prev_hash, event_type, event_data, occurred_at)

        event = AuditEvent(
            tenant_id=tenant_id,
            agent_id=agent_id,
            workflow_run_id=workflow_run_id,
            user_id=user_id,
            event_type=event_type,
            event_data=event_data,
            prev_hash=prev_hash,
            entry_hash=entry_hash,
            occurred_at=occurred_at,
        )
        self.db.add(event)
        await self.db.flush()
        await self.db.refresh(event)
        return event

    async def list(
        self,
        tenant_id: str,
        agent_id: str | None = None,
        workflow_run_id: str | None = None,
        event_type: str | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[AuditEvent]:
        query = select(AuditEvent).where(AuditEvent.tenant_id == tenant_id)
        if agent_id:
            query = query.where(AuditEvent.agent_id == agent_id)
        if workflow_run_id:
            query = query.where(AuditEvent.workflow_run_id == workflow_run_id)
        if event_type:
            query = query.where(AuditEvent.event_type == event_type)
        query = query.order_by(AuditEvent.occurred_at.desc()).offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def create_incident(self, tenant_id: str, data: IncidentCreate) -> Incident:
        incident = Incident(
            tenant_id=tenant_id,
            title=data.title,
            description=data.description,
            severity=data.severity,
            agent_id=data.agent_id,
            workflow_run_id=data.workflow_run_id,
            context=data.context,
        )
        self.db.add(incident)
        await self.db.flush()
        await self.db.refresh(incident)
        return incident

    async def list_incidents(self, tenant_id: str, skip: int = 0, limit: int = 50) -> list[Incident]:
        result = await self.db.execute(
            select(Incident)
            .where(Incident.tenant_id == tenant_id)
            .order_by(Incident.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())
