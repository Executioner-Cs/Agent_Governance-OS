"""GovernanceClient — the primary interface agents use.

Every tool call routes through the governance layer:

  Agent -> GovernanceClient.call_tool()
        -> POST /api/v1/gateway/tool-call
        -> Governance Check (kill switch, policy)
        -> Tool Gateway
        -> Policy Check
        -> Tool Execution
        -> Result Scan
        -> Trace/Audit
        -> Return result

Agents must never call external tools directly.
"""

from __future__ import annotations

from typing import Any

import httpx

from governance_sdk.exceptions import (
    GovernanceError,
    KillSwitchActiveError,
    PolicyDeniedError,
    PolicyEscalateError,
)


class GovernanceClient:
    """
    Async Python client for Agent Governance OS.

    Parameters
    ----------
    base_url:
        URL of the governance-api service.
    api_key:
        Service-identity API key for this agent.
    tenant_id:
        Tenant the agent belongs to.
    agent_id:
        Registered agent ID.
    timeout:
        HTTP request timeout in seconds.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        tenant_id: str,
        agent_id: str,
        timeout: float = 30.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.tenant_id = tenant_id
        self.agent_id = agent_id
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={
                "X-API-Key": api_key,
                "X-Tenant-ID": tenant_id,
                "X-Agent-ID": agent_id,
            },
            timeout=timeout,
        )

    # -------------------------------------------------------------------------
    # Core: tool call (the only way agents should invoke external tools)
    # -------------------------------------------------------------------------

    async def call_tool(
        self,
        tool_name: str,
        input_data: dict[str, Any],
        workflow_run_id: str | None = None,
    ) -> dict[str, Any]:
        """
        Invoke a tool through the governance layer.

        Raises
        ------
        KillSwitchActiveError
            If an active kill switch is blocking this agent.
        PolicyDeniedError
            If a policy evaluation denies the tool call.
        PolicyEscalateError
            If the call requires human approval before proceeding.
        GovernanceError
            For other governance-layer failures.
        """
        payload = {
            "tool_name": tool_name,
            "input_data": input_data,
            "agent_id": self.agent_id,
            "workflow_run_id": workflow_run_id,
        }
        response = await self._client.post("/api/v1/gateway/tool-call", json=payload)

        if response.status_code == 403:
            body = response.json()
            code = body.get("code", "")
            if code == "kill_switch_active":
                raise KillSwitchActiveError(self.agent_id)
            if code == "policy_denied":
                raise PolicyDeniedError(tool_name, body.get("matched_rule_id"))
            if code == "policy_escalate":
                raise PolicyEscalateError(tool_name, body.get("approval_id", ""))
            raise GovernanceError(body.get("detail", "Forbidden"))

        response.raise_for_status()
        return response.json()

    # -------------------------------------------------------------------------
    # Workflow lifecycle helpers
    # -------------------------------------------------------------------------

    async def create_workflow(self, trigger: dict[str, Any] | None = None) -> dict[str, Any]:
        response = await self._client.post(
            "/api/v1/workflows",
            params={"tenant_id": self.tenant_id},
            json={"agent_id": self.agent_id, "trigger": trigger},
        )
        response.raise_for_status()
        return response.json()

    async def get_workflow(self, run_id: str) -> dict[str, Any]:
        response = await self._client.get(
            f"/api/v1/workflows/{run_id}",
            params={"tenant_id": self.tenant_id},
        )
        response.raise_for_status()
        return response.json()

    async def pause_workflow(self, run_id: str) -> dict[str, Any]:
        response = await self._client.post(
            f"/api/v1/workflows/{run_id}/pause",
            params={"tenant_id": self.tenant_id},
        )
        response.raise_for_status()
        return response.json()

    async def resume_workflow(self, run_id: str) -> dict[str, Any]:
        response = await self._client.post(
            f"/api/v1/workflows/{run_id}/resume",
            params={"tenant_id": self.tenant_id},
        )
        response.raise_for_status()
        return response.json()

    async def cancel_workflow(self, run_id: str) -> dict[str, Any]:
        response = await self._client.post(
            f"/api/v1/workflows/{run_id}/cancel",
            params={"tenant_id": self.tenant_id},
        )
        response.raise_for_status()
        return response.json()

    # -------------------------------------------------------------------------
    # Agent self-registration (called once at startup)
    # -------------------------------------------------------------------------

    async def ping(self) -> bool:
        """Return True if the governance API is reachable."""
        try:
            response = await self._client.get("/health")
            return response.status_code == 200
        except httpx.RequestError:
            return False

    # -------------------------------------------------------------------------
    # Context manager support
    # -------------------------------------------------------------------------

    async def __aenter__(self) -> "GovernanceClient":
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.close()

    async def close(self) -> None:
        await self._client.aclose()
