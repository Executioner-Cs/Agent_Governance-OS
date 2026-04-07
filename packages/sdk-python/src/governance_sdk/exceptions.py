class GovernanceError(Exception):
    """Base class for all governance SDK errors."""


class PolicyDeniedError(GovernanceError):
    """Raised when a policy evaluation returns 'deny'."""

    def __init__(self, tool_name: str, matched_rule_id: str | None = None) -> None:
        self.tool_name = tool_name
        self.matched_rule_id = matched_rule_id
        super().__init__(
            f"Tool call '{tool_name}' denied by policy"
            + (f" (rule: {matched_rule_id})" if matched_rule_id else "")
        )


class PolicyEscalateError(GovernanceError):
    """Raised when a policy evaluation returns 'escalate' (approval required)."""

    def __init__(self, tool_name: str, approval_id: str) -> None:
        self.tool_name = tool_name
        self.approval_id = approval_id
        super().__init__(
            f"Tool call '{tool_name}' requires human approval (approval_id={approval_id!r})"
        )


class KillSwitchActiveError(GovernanceError):
    """Raised when a kill switch is blocking the agent."""

    def __init__(self, agent_id: str) -> None:
        self.agent_id = agent_id
        super().__init__(f"Agent '{agent_id}' is blocked by an active kill switch")
