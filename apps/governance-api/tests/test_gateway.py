"""Integration tests for the tool gateway endpoint."""

import pytest

from governance_api.models.agent import Agent, AgentStatus
from governance_api.models.tenant import Tenant


async def _seed_tenant_and_agent(db_session):
    tenant = Tenant(id="t1", name="Acme", slug="acme")
    db_session.add(tenant)
    agent = Agent(
        id="a1",
        tenant_id="t1",
        name="Test Agent",
        status=AgentStatus.active,
    )
    db_session.add(agent)
    await db_session.commit()


@pytest.mark.asyncio
async def test_gateway_allows_call_with_no_policies(client, db_session):
    await _seed_tenant_and_agent(db_session)

    resp = await client.post(
        "/api/v1/gateway/tool-call",
        headers={"X-Tenant-ID": "t1"},
        json={"tool_name": "web_search", "input_data": {"query": "hello"}, "agent_id": "a1"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["decision"] == "allow"
    assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_gateway_denies_when_policy_denies(client, db_session):
    await _seed_tenant_and_agent(db_session)

    # Create a deny policy
    await client.post(
        "/api/v1/policies",
        params={"tenant_id": "t1"},
        json={
            "name": "block-email",
            "rules": [
                {
                    "id": "r1",
                    "conditions": {"tool_name": {"eq": "email_send"}},
                    "action": "deny",
                    "priority": 10,
                }
            ],
        },
    )

    resp = await client.post(
        "/api/v1/gateway/tool-call",
        headers={"X-Tenant-ID": "t1"},
        json={"tool_name": "email_send", "input_data": {}, "agent_id": "a1"},
    )
    assert resp.status_code == 403
    assert resp.json()["code"] == "policy_denied"


@pytest.mark.asyncio
async def test_gateway_blocked_by_kill_switch(client, db_session):
    await _seed_tenant_and_agent(db_session)

    # Activate kill switch
    await client.post(
        "/api/v1/admin/kill-switches",
        params={"tenant_id": "t1"},
        json={"scope": "agent", "target_id": "a1", "reason": "test"},
    )

    resp = await client.post(
        "/api/v1/gateway/tool-call",
        headers={"X-Tenant-ID": "t1"},
        json={"tool_name": "web_search", "input_data": {}, "agent_id": "a1"},
    )
    assert resp.status_code == 403
    assert resp.json()["code"] == "kill_switch_active"
