"""Governance SDK — Python client for Agent Governance OS.

Usage:
    from governance_sdk import GovernanceClient

    client = GovernanceClient(
        base_url="http://localhost:8000",
        api_key="<service-identity-api-key>",
        tenant_id="<tenant-id>",
        agent_id="<agent-id>",
    )

    # The SDK enforces the governance flow before any tool call:
    #   Agent -> SDK -> Governance Check -> Tool Gateway -> Policy Check
    #         -> Tool -> Result Scan -> Trace/Audit

    result = await client.call_tool("web_search", {"query": "latest AI news"})
"""

from governance_sdk.client import GovernanceClient
from governance_sdk.exceptions import (
    GovernanceError,
    KillSwitchActiveError,
    PolicyDeniedError,
    PolicyEscalateError,
)

__all__ = [
    "GovernanceClient",
    "GovernanceError",
    "KillSwitchActiveError",
    "PolicyDeniedError",
    "PolicyEscalateError",
]
