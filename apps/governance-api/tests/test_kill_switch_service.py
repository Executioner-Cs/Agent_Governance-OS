"""Tests for the kill switch service."""

import pytest

from governance_api.models.agent import Agent, AgentStatus
from governance_api.models.tenant import Tenant
from governance_api.models.workflow import WorkflowRun, WorkflowStatus
from governance_api.schemas.audit import KillSwitchCreate
from governance_api.services.kill_switch_service import KillSwitchService


async def _seed(db_session):
    """Insert a tenant, agent, and workflow run for testing."""
    tenant = Tenant(id="t1", name="Acme", slug="acme")
    db_session.add(tenant)

    agent = Agent(
        id="a1",
        tenant_id="t1",
        name="Test Agent",
        status=AgentStatus.active,
    )
    db_session.add(agent)

    run = WorkflowRun(
        id="r1",
        tenant_id="t1",
        agent_id="a1",
        status=WorkflowStatus.running,
    )
    db_session.add(run)

    await db_session.commit()


@pytest.mark.asyncio
async def test_agent_kill_switch_blocks_agent(db_session):
    await _seed(db_session)
    svc = KillSwitchService(db_session)

    assert not await svc.is_blocked("t1", "a1")

    await svc.activate(
        "t1",
        KillSwitchCreate(scope="agent", target_id="a1", reason="test"),
        activated_by="admin",
    )
    await db_session.commit()

    assert await svc.is_blocked("t1", "a1")
    assert not await svc.is_blocked("t1", "other-agent")


@pytest.mark.asyncio
async def test_tenant_kill_switch_blocks_all_agents(db_session):
    await _seed(db_session)
    svc = KillSwitchService(db_session)

    await svc.activate(
        "t1",
        KillSwitchCreate(scope="tenant", reason="incident"),
        activated_by="admin",
    )
    await db_session.commit()

    assert await svc.is_blocked("t1", "a1")
    assert await svc.is_blocked("t1", "any-agent")


@pytest.mark.asyncio
async def test_kill_switch_suspends_agent(db_session):
    await _seed(db_session)
    svc = KillSwitchService(db_session)

    await svc.activate(
        "t1",
        KillSwitchCreate(scope="agent", target_id="a1"),
        activated_by="admin",
    )
    await db_session.commit()

    from sqlalchemy import select
    result = await db_session.execute(select(Agent).where(Agent.id == "a1"))
    agent = result.scalar_one()
    assert agent.status == AgentStatus.suspended


@pytest.mark.asyncio
async def test_kill_switch_kills_workflows(db_session):
    await _seed(db_session)
    svc = KillSwitchService(db_session)

    await svc.activate(
        "t1",
        KillSwitchCreate(scope="agent", target_id="a1"),
        activated_by="admin",
    )
    await db_session.commit()

    from sqlalchemy import select
    result = await db_session.execute(select(WorkflowRun).where(WorkflowRun.id == "r1"))
    run = result.scalar_one()
    assert run.status == WorkflowStatus.killed


@pytest.mark.asyncio
async def test_deactivate_kill_switch(db_session):
    await _seed(db_session)
    svc = KillSwitchService(db_session)

    switch = await svc.activate(
        "t1",
        KillSwitchCreate(scope="agent", target_id="a1"),
        activated_by="admin",
    )
    await db_session.commit()

    assert await svc.is_blocked("t1", "a1")

    await svc.deactivate("t1", switch.id, deactivated_by="admin")
    await db_session.commit()

    assert not await svc.is_blocked("t1", "a1")
