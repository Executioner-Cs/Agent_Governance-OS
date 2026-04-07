import axios from 'axios'

export const BASE = ''  // proxied via vite dev server
export const DEFAULT_TENANT = 'acme'

export const api = axios.create({ baseURL: BASE })

// ── Types ────────────────────────────────────────────────────────────────────

export interface Agent {
  id: string
  tenant_id: string
  name: string
  description?: string
  model_provider?: string
  model_name?: string
  status: 'active' | 'suspended' | 'terminated'
  risk_tier: 'low' | 'medium' | 'high' | 'critical'
  allowed_tool_ids: string[]
  metadata_?: Record<string, unknown>
  created_at: string
  updated_at: string
}

export interface Tool {
  id: string
  tenant_id: string
  name: string
  description?: string
  endpoint?: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface ToolBinding {
  id: string
  agent_id: string
  tool_id: string
  is_active: boolean
  created_at: string
}

export interface PolicyRule {
  id: string
  description?: string
  conditions: Record<string, unknown>
  action: 'allow' | 'deny' | 'escalate' | 'redact'
  priority: number
}

export interface PolicyBundle {
  id: string
  tenant_id: string
  name: string
  description?: string
  rules: PolicyRule[]
  priority: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface WorkflowRun {
  id: string
  tenant_id: string
  agent_id: string
  status: string
  trigger?: Record<string, unknown>
  started_at?: string
  ended_at?: string
  created_at: string
}

export interface AuditEvent {
  id: string
  tenant_id: string
  agent_id?: string
  workflow_run_id?: string
  event_type: string
  event_data?: Record<string, unknown>
  occurred_at: string
}

export interface Incident {
  id: string
  tenant_id: string
  title: string
  description?: string
  severity: string
  status: string
  agent_id?: string
  created_at: string
  resolved_at?: string
}

export interface KillSwitch {
  id: string
  tenant_id: string
  scope: 'global' | 'tenant' | 'agent'
  target_id?: string
  reason?: string
  activated_by: string
  is_active: boolean
  activated_at: string
  deactivated_at?: string
}

export interface MonitoringOverview {
  tenant_id: string
  window_hours: number
  total_agents: number
  active_agents: number
  suspended_agents: number
  terminated_agents: number
  sandboxed_agents: number
  decisions: { key: string; count: number }[]
  tool_touches: { key: string; count: number }[]
  data_access: { key: string; count: number }[]
  controls: {
    agent_id: string
    agent_name: string
    status: string
    sandbox_mode: boolean
    blocked_by_kill_switch: boolean
  }[]
  recent_events: {
    event_type: string
    agent_id?: string
    tool_name?: string
    decision?: string
    occurred_at: string
  }[]
}

// ── API calls ────────────────────────────────────────────────────────────────

const q = (tenant: string) => ({ params: { tenant_id: tenant } })

export const agentsApi = {
  list: (tenant: string) => api.get<Agent[]>('/api/v1/agents', q(tenant)).then(r => r.data),
  get: (tenant: string, id: string) => api.get<Agent>(`/api/v1/agents/${id}`, q(tenant)).then(r => r.data),
  create: (tenant: string, data: Partial<Agent>) => api.post<Agent>('/api/v1/agents', data, q(tenant)).then(r => r.data),
  update: (tenant: string, id: string, data: Partial<Agent>) => api.patch<Agent>(`/api/v1/agents/${id}`, data, q(tenant)).then(r => r.data),
  delete: (tenant: string, id: string) => api.delete(`/api/v1/agents/${id}`, q(tenant)),
  suspend: (tenant: string, id: string) => api.post<Agent>(`/api/v1/agents/${id}/suspend`, {}, q(tenant)).then(r => r.data),
  terminate: (tenant: string, id: string) => api.post<Agent>(`/api/v1/agents/${id}/terminate`, {}, q(tenant)).then(r => r.data),
}

export const toolsApi = {
  list: (tenant: string) => api.get<Tool[]>('/api/v1/tools', q(tenant)).then(r => r.data),
  create: (tenant: string, data: Partial<Tool>) => api.post<Tool>('/api/v1/tools', data, q(tenant)).then(r => r.data),
  delete: (tenant: string, id: string) => api.delete(`/api/v1/tools/${id}`, q(tenant)),
  getBindings: (tenant: string, agentId: string) => api.get<ToolBinding[]>(`/api/v1/tools/bindings/${agentId}`, q(tenant)).then(r => r.data),
  bind: (tenant: string, agentId: string, toolId: string) => api.post<ToolBinding>('/api/v1/tools/bindings', { agent_id: agentId, tool_id: toolId }, q(tenant)).then(r => r.data),
}

export const policiesApi = {
  list: (tenant: string) => api.get<PolicyBundle[]>('/api/v1/policies', q(tenant)).then(r => r.data),
  create: (tenant: string, data: Partial<PolicyBundle>) => api.post<PolicyBundle>('/api/v1/policies', data, q(tenant)).then(r => r.data),
  update: (tenant: string, id: string, data: Partial<PolicyBundle>) => api.patch<PolicyBundle>(`/api/v1/policies/${id}`, data, q(tenant)).then(r => r.data),
  delete: (tenant: string, id: string) => api.delete(`/api/v1/policies/${id}`, q(tenant)),
}

export const workflowsApi = {
  list: (tenant: string) => api.get<WorkflowRun[]>('/api/v1/workflows', q(tenant)).then(r => r.data),
  create: (tenant: string, data: Partial<WorkflowRun>) => api.post<WorkflowRun>('/api/v1/workflows', data, q(tenant)).then(r => r.data),
  start: (tenant: string, id: string) => api.post<WorkflowRun>(`/api/v1/workflows/${id}/start`, {}, q(tenant)).then(r => r.data),
  pause: (tenant: string, id: string) => api.post<WorkflowRun>(`/api/v1/workflows/${id}/pause`, {}, q(tenant)).then(r => r.data),
  resume: (tenant: string, id: string) => api.post<WorkflowRun>(`/api/v1/workflows/${id}/resume`, {}, q(tenant)).then(r => r.data),
  cancel: (tenant: string, id: string) => api.post<WorkflowRun>(`/api/v1/workflows/${id}/cancel`, {}, q(tenant)).then(r => r.data),
}

export const auditApi = {
  events: (tenant: string, agentId?: string, eventType?: string) =>
    api.get<AuditEvent[]>('/api/v1/audit/events', { params: { tenant_id: tenant, agent_id: agentId, event_type: eventType, limit: 100 } }).then(r => r.data),
  incidents: (tenant: string) => api.get<Incident[]>('/api/v1/audit/incidents', q(tenant)).then(r => r.data),
}

export const adminApi = {
  listKillSwitches: (tenant: string, activeOnly = false) =>
    api.get<KillSwitch[]>('/api/v1/admin/kill-switches', { params: { tenant_id: tenant, active_only: activeOnly } }).then(r => r.data),
  activateKillSwitch: (tenant: string, data: { scope: string; target_id?: string; reason: string }) =>
    api.post<KillSwitch>('/api/v1/admin/kill-switches', data, q(tenant)).then(r => r.data),
  deactivateKillSwitch: (tenant: string, id: string) =>
    api.post<KillSwitch>(`/api/v1/admin/kill-switches/${id}/deactivate`, {}, q(tenant)).then(r => r.data),
  enableSandbox: (tenant: string, agentId: string, reason = 'manual') =>
    api.post(`/api/v1/admin/sandbox/${agentId}/enable`, {}, { params: { tenant_id: tenant, reason } }).then(r => r.data),
  disableSandbox: (tenant: string, agentId: string) =>
    api.post(`/api/v1/admin/sandbox/${agentId}/disable`, {}, q(tenant)).then(r => r.data),
}

export const monitoringApi = {
  overview: (tenant: string, windowHours = 48) =>
    api.get<MonitoringOverview>('/api/v1/monitoring/overview', { params: { tenant_id: tenant, window_hours: windowHours } }).then(r => r.data),
}

export const gatewayApi = {
  toolCall: (tenant: string, agentId: string, toolName: string, inputData: Record<string, unknown>) =>
    api.post(
      '/api/v1/gateway/tool-call',
      { agent_id: agentId, tool_name: toolName, input_data: inputData },
      { headers: { 'X-Tenant-ID': tenant } }
    ).then(r => ({ status: r.status, data: r.data }))
    .catch(e => ({ status: e.response?.status ?? 0, data: e.response?.data ?? { error: String(e) } })),
}
