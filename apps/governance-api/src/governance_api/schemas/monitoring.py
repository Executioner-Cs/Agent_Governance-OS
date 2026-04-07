from pydantic import BaseModel


class MetricCount(BaseModel):
    key: str
    count: int


class AgentControlState(BaseModel):
    agent_id: str
    agent_name: str
    status: str
    sandbox_mode: bool
    blocked_by_kill_switch: bool


class RecentEvent(BaseModel):
    event_type: str
    agent_id: str | None
    tool_name: str | None
    decision: str | None
    occurred_at: str


class MonitoringOverviewResponse(BaseModel):
    tenant_id: str
    window_hours: int
    total_agents: int
    active_agents: int
    suspended_agents: int
    terminated_agents: int
    sandboxed_agents: int
    decisions: list[MetricCount]
    tool_touches: list[MetricCount]
    data_access: list[MetricCount]
    controls: list[AgentControlState]
    recent_events: list[RecentEvent]
