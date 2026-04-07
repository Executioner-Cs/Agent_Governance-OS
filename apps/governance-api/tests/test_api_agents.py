"""Integration tests for the agents API endpoints."""

import pytest


@pytest.mark.asyncio
async def test_create_and_get_agent(client):
    # Create
    resp = await client.post(
        "/api/v1/agents",
        params={"tenant_id": "t1"},
        json={"name": "Research Agent", "risk_tier": "low"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Research Agent"
    assert data["status"] == "active"
    assert data["risk_tier"] == "low"
    agent_id = data["id"]

    # Get
    resp = await client.get(f"/api/v1/agents/{agent_id}", params={"tenant_id": "t1"})
    assert resp.status_code == 200
    assert resp.json()["id"] == agent_id


@pytest.mark.asyncio
async def test_list_agents(client):
    for name in ["Agent A", "Agent B"]:
        await client.post(
            "/api/v1/agents",
            params={"tenant_id": "t1"},
            json={"name": name},
        )

    resp = await client.get("/api/v1/agents", params={"tenant_id": "t1"})
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_update_agent(client):
    resp = await client.post(
        "/api/v1/agents",
        params={"tenant_id": "t1"},
        json={"name": "Old Name"},
    )
    agent_id = resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/agents/{agent_id}",
        params={"tenant_id": "t1"},
        json={"name": "New Name"},
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "New Name"


@pytest.mark.asyncio
async def test_suspend_agent(client):
    resp = await client.post(
        "/api/v1/agents",
        params={"tenant_id": "t1"},
        json={"name": "Agent to Suspend"},
    )
    agent_id = resp.json()["id"]

    resp = await client.post(f"/api/v1/agents/{agent_id}/suspend", params={"tenant_id": "t1"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "suspended"


@pytest.mark.asyncio
async def test_delete_agent(client):
    resp = await client.post(
        "/api/v1/agents",
        params={"tenant_id": "t1"},
        json={"name": "Temp Agent"},
    )
    agent_id = resp.json()["id"]

    resp = await client.delete(f"/api/v1/agents/{agent_id}", params={"tenant_id": "t1"})
    assert resp.status_code == 200

    resp = await client.get(f"/api/v1/agents/{agent_id}", params={"tenant_id": "t1"})
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_get_nonexistent_agent(client):
    resp = await client.get("/api/v1/agents/does-not-exist", params={"tenant_id": "t1"})
    assert resp.status_code == 404
