import { useState } from 'react'
import { useWorkflows, useCreateWorkflow, useWorkflowAction, useAgents } from '../lib/hooks'
import { Card, Btn, StatusBadge, SectionHeader, Spinner, Empty, Table, Th, Td, Modal, Select, Input } from '../components/ui'
import { Plus, Play, Pause, RotateCcw, X, GitBranch } from 'lucide-react'

export default function Workflows() {
  const { data: workflows, isLoading } = useWorkflows()
  const { data: agents } = useAgents()
  const createWorkflow = useCreateWorkflow()
  const workflowAction = useWorkflowAction()

  const [showCreate, setShowCreate] = useState(false)
  const [agentId, setAgentId] = useState('')
  const [trigger, setTrigger] = useState('Summarise the latest AI research')

  const handleCreate = async () => {
    await createWorkflow.mutateAsync({ agent_id: agentId, trigger: { user_message: trigger } })
    setShowCreate(false)
    setAgentId('')
    setTrigger('')
  }

  const act = (id: string, action: 'start' | 'pause' | 'resume' | 'cancel') => workflowAction.mutate({ id, action })

  const agentName = (id: string) => agents?.find(a => a.id === id)?.name ?? id.slice(0, 8)

  if (isLoading) return <Spinner />

  const byStatus = (s: string) => workflows?.filter(w => w.status === s).length ?? 0

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Workflow Runs"
        action={
          <Btn onClick={() => setShowCreate(true)}>
            <Plus size={14} /> New Run
          </Btn>
        }
      />

      <div className="grid grid-cols-4 gap-3">
        {[
          { label: 'Running', status: 'running', color: 'text-blue-400' },
          { label: 'Queued', status: 'queued', color: 'text-[#6b85b0]' },
          { label: 'Completed', status: 'completed', color: 'text-emerald-400' },
          { label: 'Killed', status: 'killed', color: 'text-red-400' },
        ].map(({ label, status, color }) => (
          <Card key={status} className="py-3">
            <p className="text-xs text-[#6b85b0]">{label}</p>
            <p className={`text-2xl font-bold mt-1 ${color}`}>{byStatus(status)}</p>
          </Card>
        ))}
      </div>

      <Card className="p-0">
        {(!workflows || workflows.length === 0) ? (
          <Empty message="No workflow runs yet." />
        ) : (
          <Table>
            <thead>
              <tr><Th>Run ID</Th><Th>Agent</Th><Th>Status</Th><Th>Trigger</Th><Th>Started</Th><Th>Actions</Th></tr>
            </thead>
            <tbody>
              {workflows.map(wf => (
                <tr key={wf.id} className="hover:bg-[#141f35]">
                  <Td>
                    <div className="flex items-center gap-2">
                      <GitBranch size={13} className="text-[#6b85b0]" />
                      <code className="text-xs font-mono text-[#6b85b0]">{wf.id.slice(0, 12)}…</code>
                    </div>
                  </Td>
                  <Td className="text-white">{agentName(wf.agent_id)}</Td>
                  <Td><StatusBadge status={wf.status} /></Td>
                  <Td className="max-w-xs truncate text-[#6b85b0] text-xs">
                    {wf.trigger ? JSON.stringify(wf.trigger).slice(0, 60) : '—'}
                  </Td>
                  <Td className="text-[#6b85b0] text-xs">
                    {wf.started_at ? new Date(wf.started_at).toLocaleString() : '—'}
                  </Td>
                  <Td>
                    <div className="flex items-center gap-1">
                      {wf.status === 'queued' && (
                        <Btn size="sm" variant="primary" onClick={() => act(wf.id, 'start')} title="Start">
                          <Play size={11} />
                        </Btn>
                      )}
                      {wf.status === 'running' && (
                        <Btn size="sm" variant="outline" onClick={() => act(wf.id, 'pause')} title="Pause">
                          <Pause size={11} />
                        </Btn>
                      )}
                      {wf.status === 'paused' && (
                        <Btn size="sm" variant="primary" onClick={() => act(wf.id, 'resume')} title="Resume">
                          <RotateCcw size={11} />
                        </Btn>
                      )}
                      {['queued', 'running', 'paused', 'waiting_approval'].includes(wf.status) && (
                        <Btn size="sm" variant="danger" onClick={() => act(wf.id, 'cancel')} title="Cancel">
                          <X size={11} />
                        </Btn>
                      )}
                    </div>
                  </Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>

      <Modal open={showCreate} onClose={() => setShowCreate(false)} title="New Workflow Run">
        <div className="space-y-3">
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Agent *</label>
            <Select value={agentId} onChange={e => setAgentId(e.target.value)}>
              <option value="">Select agent…</option>
              {agents?.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
            </Select>
          </div>
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Trigger message</label>
            <Input value={trigger} onChange={e => setTrigger(e.target.value)} placeholder="Summarise the latest AI research" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Btn variant="outline" onClick={() => setShowCreate(false)}>Cancel</Btn>
            <Btn onClick={handleCreate} disabled={!agentId || createWorkflow.isPending}>
              {createWorkflow.isPending ? 'Creating…' : 'Create Run'}
            </Btn>
          </div>
        </div>
      </Modal>
    </div>
  )
}
