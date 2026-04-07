import { useState } from 'react'
import { useAgents, useCreateAgent, useSuspendAgent, useTerminateAgent, useEnableSandbox, useDisableSandbox, useDeleteAgent } from '../lib/hooks'
import type { Agent } from '../lib/api'
import { Card, Btn, Badge, StatusBadge, RiskBadge, Modal, Input, Select, SectionHeader, Spinner, Empty, Table, Th, Td } from '../components/ui'
import { Plus, Pause, Skull, Lock, LockOpen, Trash2, Bot } from 'lucide-react'

type FormState = { name: string; description: string; model_provider: string; model_name: string; risk_tier: 'low' | 'medium' | 'high' | 'critical' }
const defaultForm: FormState = { name: '', description: '', model_provider: 'openai', model_name: 'gpt-4o', risk_tier: 'low' }

export default function Agents() {
  const { data: agents, isLoading } = useAgents()
  const createAgent = useCreateAgent()
  const suspendAgent = useSuspendAgent()
  const terminateAgent = useTerminateAgent()
  const enableSandbox = useEnableSandbox()
  const disableSandbox = useDisableSandbox()
  const deleteAgent = useDeleteAgent()

  const [showCreate, setShowCreate] = useState(false)
  const [form, setForm] = useState<FormState>(defaultForm)
  const [selected, setSelected] = useState<Agent | null>(null)

  const handleCreate = async () => {
    await createAgent.mutateAsync(form)
    setShowCreate(false)
    setForm(defaultForm)
  }

  if (isLoading) return <Spinner />

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Agent Registry"
        action={
          <Btn onClick={() => setShowCreate(true)}>
            <Plus size={14} /> Register Agent
          </Btn>
        }
      />

      {/* Summary cards */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {(['active', 'suspended', 'terminated'] as const).map(s => (
          <Card key={s} className="py-3">
            <p className="text-xs text-[#6b85b0] uppercase">{s}</p>
            <p className="text-2xl font-bold text-white mt-1">
              {agents?.filter(a => a.status === s).length ?? 0}
            </p>
          </Card>
        ))}
        <Card className="py-3">
          <p className="text-xs text-[#6b85b0] uppercase">Sandboxed</p>
          <p className="text-2xl font-bold text-orange-400 mt-1">
            {agents?.filter(a => (a.metadata_ as Record<string, unknown>)?.sandbox_mode).length ?? 0}
          </p>
        </Card>
      </div>

      {/* Table */}
      <Card className="p-0">
        {(!agents || agents.length === 0) ? <Empty message="No agents registered. Click Register Agent to add one." /> : (
          <Table>
            <thead>
              <tr>
                <Th>Agent</Th><Th>Model</Th><Th>Risk</Th><Th>Status</Th><Th>Sandbox</Th><Th>Actions</Th>
              </tr>
            </thead>
            <tbody>
              {agents.map(agent => {
                const sandboxed = !!(agent.metadata_ as Record<string, unknown>)?.sandbox_mode
                return (
                  <tr key={agent.id} className="hover:bg-[#141f35] cursor-pointer" onClick={() => setSelected(agent)}>
                    <Td>
                      <div className="flex items-center gap-2">
                        <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-blue-600/20">
                          <Bot size={13} className="text-blue-400" />
                        </div>
                        <div>
                          <p className="font-medium text-white text-sm">{agent.name}</p>
                          <p className="text-[10px] text-[#6b85b0] font-mono">{agent.id.slice(0, 12)}…</p>
                        </div>
                      </div>
                    </Td>
                    <Td>
                      <p className="text-white">{agent.model_name || '—'}</p>
                      <p className="text-[10px] text-[#6b85b0]">{agent.model_provider}</p>
                    </Td>
                    <Td><RiskBadge tier={agent.risk_tier} /></Td>
                    <Td><StatusBadge status={agent.status} /></Td>
                    <Td>
                      {sandboxed
                        ? <Badge color="orange">🔒 sandbox</Badge>
                        : <span className="text-xs text-[#6b85b0]">—</span>}
                    </Td>
                    <Td>
                      <div className="flex items-center gap-1" onClick={e => e.stopPropagation()}>
                        {agent.status === 'active' && (
                          <Btn size="sm" variant="outline" title="Suspend" onClick={() => suspendAgent.mutate(agent.id)}>
                            <Pause size={11} />
                          </Btn>
                        )}
                        <Btn size="sm" variant="danger" title="Terminate" onClick={() => { if (confirm('Terminate agent?')) terminateAgent.mutate(agent.id) }}>
                          <Skull size={11} />
                        </Btn>
                        {sandboxed ? (
                          <Btn size="sm" variant="ghost" title="Disable sandbox" onClick={() => disableSandbox.mutate(agent.id)}>
                            <LockOpen size={11} />
                          </Btn>
                        ) : (
                          <Btn size="sm" variant="ghost" title="Enable sandbox" onClick={() => enableSandbox.mutate({ id: agent.id })}>
                            <Lock size={11} />
                          </Btn>
                        )}
                        <Btn size="sm" variant="ghost" title="Delete" onClick={() => { if (confirm('Delete agent?')) deleteAgent.mutate(agent.id) }}>
                          <Trash2 size={11} />
                        </Btn>
                      </div>
                    </Td>
                  </tr>
                )
              })}
            </tbody>
          </Table>
        )}
      </Card>

      {/* Create modal */}
      <Modal open={showCreate} onClose={() => setShowCreate(false)} title="Register New Agent">
        <div className="space-y-3">
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Name *</label>
            <Input placeholder="Research Agent" value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} />
          </div>
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Description</label>
            <Input placeholder="What this agent does…" value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))} />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-[#6b85b0] mb-1 block">Provider</label>
              <Select value={form.model_provider} onChange={e => setForm(f => ({ ...f, model_provider: e.target.value }))}>
                <option value="openai">OpenAI</option>
                <option value="anthropic">Anthropic</option>
                <option value="google">Google</option>
                <option value="custom">Custom</option>
              </Select>
            </div>
            <div>
              <label className="text-xs text-[#6b85b0] mb-1 block">Model</label>
              <Input placeholder="gpt-4o" value={form.model_name} onChange={e => setForm(f => ({ ...f, model_name: e.target.value }))} />
            </div>
          </div>
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Risk Tier</label>
            <Select value={form.risk_tier} onChange={e => setForm(f => ({ ...f, risk_tier: e.target.value as 'low' | 'medium' | 'high' | 'critical' }))}>
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="critical">Critical</option>

            </Select>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Btn variant="outline" onClick={() => setShowCreate(false)}>Cancel</Btn>
            <Btn onClick={handleCreate} disabled={!form.name || createAgent.isPending}>
              {createAgent.isPending ? 'Creating…' : 'Create Agent'}
            </Btn>
          </div>
        </div>
      </Modal>

      {/* Detail modal */}
      {selected && (
        <Modal open={!!selected} onClose={() => setSelected(null)} title={selected.name}>
          <div className="space-y-3 text-sm">
            <div className="grid grid-cols-2 gap-3">
              <div><p className="text-xs text-[#6b85b0]">ID</p><p className="font-mono text-white text-xs">{selected.id}</p></div>
              <div><p className="text-xs text-[#6b85b0]">Tenant</p><p className="text-white">{selected.tenant_id}</p></div>
              <div><p className="text-xs text-[#6b85b0]">Status</p><StatusBadge status={selected.status} /></div>
              <div><p className="text-xs text-[#6b85b0]">Risk Tier</p><RiskBadge tier={selected.risk_tier} /></div>
              <div><p className="text-xs text-[#6b85b0]">Model</p><p className="text-white">{selected.model_provider} / {selected.model_name}</p></div>
              <div><p className="text-xs text-[#6b85b0]">Created</p><p className="text-white">{new Date(selected.created_at).toLocaleDateString()}</p></div>
            </div>
            {selected.description && (
              <div><p className="text-xs text-[#6b85b0]">Description</p><p className="text-white">{selected.description}</p></div>
            )}
            <div className="flex justify-end pt-1">
              <Btn variant="outline" onClick={() => setSelected(null)}>Close</Btn>
            </div>
          </div>
        </Modal>
      )}
    </div>
  )
}
