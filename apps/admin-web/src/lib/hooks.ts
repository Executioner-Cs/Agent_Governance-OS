import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import {
  agentsApi, toolsApi, policiesApi, workflowsApi,
  auditApi, adminApi, monitoringApi, DEFAULT_TENANT,
} from './api'

const T = DEFAULT_TENANT

// ── Agents ───────────────────────────────────────────────────────────────────
export const useAgents = () => useQuery({ queryKey: ['agents', T], queryFn: () => agentsApi.list(T), refetchInterval: 10000 })
export const useAgent = (id: string) => useQuery({ queryKey: ['agent', T, id], queryFn: () => agentsApi.get(T, id), enabled: !!id })

export const useCreateAgent = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: (data: Parameters<typeof agentsApi.create>[1]) => agentsApi.create(T, data), onSuccess: () => qc.invalidateQueries({ queryKey: ['agents'] }) })
}
export const useUpdateAgent = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: ({ id, data }: { id: string; data: Parameters<typeof agentsApi.update>[2] }) => agentsApi.update(T, id, data), onSuccess: () => qc.invalidateQueries({ queryKey: ['agents'] }) })
}
export const useDeleteAgent = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: (id: string) => agentsApi.delete(T, id), onSuccess: () => qc.invalidateQueries({ queryKey: ['agents'] }) })
}
export const useSuspendAgent = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: (id: string) => agentsApi.suspend(T, id), onSuccess: () => qc.invalidateQueries({ queryKey: ['agents'] }) })
}
export const useTerminateAgent = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: (id: string) => agentsApi.terminate(T, id), onSuccess: () => qc.invalidateQueries({ queryKey: ['agents'] }) })
}

// ── Tools ────────────────────────────────────────────────────────────────────
export const useTools = () => useQuery({ queryKey: ['tools', T], queryFn: () => toolsApi.list(T), refetchInterval: 15000 })
export const useCreateTool = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: (data: Parameters<typeof toolsApi.create>[1]) => toolsApi.create(T, data), onSuccess: () => qc.invalidateQueries({ queryKey: ['tools'] }) })
}
export const useBindTool = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: ({ agentId, toolId }: { agentId: string; toolId: string }) => toolsApi.bind(T, agentId, toolId), onSuccess: () => qc.invalidateQueries({ queryKey: ['agents', 'tools'] }) })
}
export const useToolBindings = (agentId: string) => useQuery({ queryKey: ['bindings', T, agentId], queryFn: () => toolsApi.getBindings(T, agentId), enabled: !!agentId })

// ── Policies ─────────────────────────────────────────────────────────────────
export const usePolicies = () => useQuery({ queryKey: ['policies', T], queryFn: () => policiesApi.list(T), refetchInterval: 15000 })
export const useCreatePolicy = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: (data: Parameters<typeof policiesApi.create>[1]) => policiesApi.create(T, data), onSuccess: () => qc.invalidateQueries({ queryKey: ['policies'] }) })
}
export const useDeletePolicy = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: (id: string) => policiesApi.delete(T, id), onSuccess: () => qc.invalidateQueries({ queryKey: ['policies'] }) })
}

// ── Workflows ────────────────────────────────────────────────────────────────
export const useWorkflows = () => useQuery({ queryKey: ['workflows', T], queryFn: () => workflowsApi.list(T), refetchInterval: 5000 })
export const useCreateWorkflow = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: (data: Parameters<typeof workflowsApi.create>[1]) => workflowsApi.create(T, data), onSuccess: () => qc.invalidateQueries({ queryKey: ['workflows'] }) })
}
export const useWorkflowAction = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, action }: { id: string; action: 'start' | 'pause' | 'resume' | 'cancel' }) => workflowsApi[action](T, id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['workflows'] }),
  })
}

// ── Audit ────────────────────────────────────────────────────────────────────
export const useAuditEvents = (agentId?: string, eventType?: string) =>
  useQuery({ queryKey: ['audit-events', T, agentId, eventType], queryFn: () => auditApi.events(T, agentId, eventType), refetchInterval: 8000 })
export const useIncidents = () => useQuery({ queryKey: ['incidents', T], queryFn: () => auditApi.incidents(T), refetchInterval: 8000 })

// ── Admin / Kill Switch ───────────────────────────────────────────────────────
export const useKillSwitches = (activeOnly = false) =>
  useQuery({ queryKey: ['kill-switches', T, activeOnly], queryFn: () => adminApi.listKillSwitches(T, activeOnly), refetchInterval: 5000 })

export const useActivateKillSwitch = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (data: Parameters<typeof adminApi.activateKillSwitch>[1]) => adminApi.activateKillSwitch(T, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['kill-switches'] }); qc.invalidateQueries({ queryKey: ['agents'] }) },
  })
}
export const useDeactivateKillSwitch = () => {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (id: string) => adminApi.deactivateKillSwitch(T, id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['kill-switches'] }); qc.invalidateQueries({ queryKey: ['agents'] }) },
  })
}
export const useEnableSandbox = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: ({ id, reason }: { id: string; reason?: string }) => adminApi.enableSandbox(T, id, reason), onSuccess: () => qc.invalidateQueries({ queryKey: ['agents'] }) })
}
export const useDisableSandbox = () => {
  const qc = useQueryClient()
  return useMutation({ mutationFn: (id: string) => adminApi.disableSandbox(T, id), onSuccess: () => qc.invalidateQueries({ queryKey: ['agents'] }) })
}

// ── Monitoring ───────────────────────────────────────────────────────────────
export const useMonitoring = (windowHours = 48) =>
  useQuery({ queryKey: ['monitoring', T, windowHours], queryFn: () => monitoringApi.overview(T, windowHours), refetchInterval: 10000 })
