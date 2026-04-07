import { useState } from 'react'
import { useTools, useCreateTool, useAgents, useBindTool, useToolBindings } from '../lib/hooks'
import { Card, Btn, SectionHeader, Spinner, Empty, Table, Th, Td, Modal, Input, Select } from '../components/ui'
import { Plus, Link2, Wrench } from 'lucide-react'

const defaultForm = { name: '', description: '', endpoint: '' }

export default function Tools() {
  const { data: tools, isLoading } = useTools()
  const { data: agents } = useAgents()
  const createTool = useCreateTool()
  const bindTool = useBindTool()

  const [showCreate, setShowCreate] = useState(false)
  const [showBind, setShowBind] = useState(false)
  const [form, setForm] = useState(defaultForm)
  const [bindForm, setBindForm] = useState({ agentId: '', toolId: '' })

  const handleCreate = async () => {
    await createTool.mutateAsync(form)
    setShowCreate(false)
    setForm(defaultForm)
  }

  const handleBind = async () => {
    await bindTool.mutateAsync({ agentId: bindForm.agentId, toolId: bindForm.toolId })
    setShowBind(false)
    setBindForm({ agentId: '', toolId: '' })
  }

  if (isLoading) return <Spinner />

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Tool Registry"
        action={
          <div className="flex gap-2">
            <Btn variant="outline" onClick={() => setShowBind(true)}>
              <Link2 size={13} /> Bind to Agent
            </Btn>
            <Btn onClick={() => setShowCreate(true)}>
              <Plus size={14} /> Register Tool
            </Btn>
          </div>
        }
      />

      <Card className="p-0">
        {(!tools || tools.length === 0) ? <Empty message="No tools registered yet." /> : (
          <Table>
            <thead>
              <tr>
                <Th>Tool</Th><Th>Endpoint</Th><Th>Status</Th><Th>Registered</Th>
              </tr>
            </thead>
            <tbody>
              {tools.map(tool => (
                <tr key={tool.id} className="hover:bg-[#141f35]">
                  <Td>
                    <div className="flex items-center gap-2">
                      <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-indigo-600/20">
                        <Wrench size={13} className="text-indigo-400" />
                      </div>
                      <div>
                        <p className="font-medium text-white">{tool.name}</p>
                        <p className="text-[10px] text-[#6b85b0]">{tool.description}</p>
                      </div>
                    </div>
                  </Td>
                  <Td><code className="text-xs text-[#6b85b0] font-mono">{tool.endpoint || '—'}</code></Td>
                  <Td>
                    <span className={tool.is_active ? 'text-emerald-400 text-xs font-medium' : 'text-red-400 text-xs'}>
                      {tool.is_active ? '● active' : '● inactive'}
                    </span>
                  </Td>
                  <Td className="text-[#6b85b0] text-xs">{new Date(tool.created_at).toLocaleDateString()}</Td>
                </tr>
              ))}
            </tbody>
          </Table>
        )}
      </Card>

      {/* Bindings per agent */}
      {agents && agents.map(agent => <AgentBindings key={agent.id} agentId={agent.id} agentName={agent.name} />)}

      {/* Create tool modal */}
      <Modal open={showCreate} onClose={() => setShowCreate(false)} title="Register New Tool">
        <div className="space-y-3">
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Name *</label>
            <Input placeholder="web_search" value={form.name} onChange={e => setForm(f => ({ ...f, name: e.target.value }))} />
          </div>
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Description</label>
            <Input placeholder="Searches the web" value={form.description} onChange={e => setForm(f => ({ ...f, description: e.target.value }))} />
          </div>
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Endpoint</label>
            <Input placeholder="http://tool-gateway/tools/web_search" value={form.endpoint} onChange={e => setForm(f => ({ ...f, endpoint: e.target.value }))} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Btn variant="outline" onClick={() => setShowCreate(false)}>Cancel</Btn>
            <Btn onClick={handleCreate} disabled={!form.name || createTool.isPending}>
              {createTool.isPending ? 'Creating…' : 'Create Tool'}
            </Btn>
          </div>
        </div>
      </Modal>

      {/* Bind modal */}
      <Modal open={showBind} onClose={() => setShowBind(false)} title="Bind Tool to Agent">
        <div className="space-y-3">
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Agent</label>
            <Select value={bindForm.agentId} onChange={e => setBindForm(f => ({ ...f, agentId: e.target.value }))}>
              <option value="">Select agent…</option>
              {agents?.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
            </Select>
          </div>
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Tool</label>
            <Select value={bindForm.toolId} onChange={e => setBindForm(f => ({ ...f, toolId: e.target.value }))}>
              <option value="">Select tool…</option>
              {tools?.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
            </Select>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Btn variant="outline" onClick={() => setShowBind(false)}>Cancel</Btn>
            <Btn onClick={handleBind} disabled={!bindForm.agentId || !bindForm.toolId || bindTool.isPending}>
              {bindTool.isPending ? 'Binding…' : 'Bind'}
            </Btn>
          </div>
        </div>
      </Modal>
    </div>
  )
}

function AgentBindings({ agentId, agentName }: { agentId: string; agentName: string }) {
  const { data: bindings } = useToolBindings(agentId)
  if (!bindings || bindings.length === 0) return null
  return (
    <Card>
      <p className="text-xs font-semibold text-[#6b85b0] mb-2 uppercase">Bindings for {agentName}</p>
      <div className="flex flex-wrap gap-2">
        {bindings.map(b => (
          <span key={b.id} className="flex items-center gap-1 rounded-md bg-blue-500/10 border border-blue-500/20 px-2 py-1 text-xs text-blue-300">
            <Link2 size={10} /> {b.tool_id.slice(0, 8)}
          </span>
        ))}
      </div>
    </Card>
  )
}
