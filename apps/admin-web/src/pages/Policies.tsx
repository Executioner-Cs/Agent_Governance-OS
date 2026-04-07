import { useState } from 'react'
import { usePolicies, useCreatePolicy, useDeletePolicy } from '../lib/hooks'
import { Card, Btn, Badge, SectionHeader, Spinner, Empty, Modal, Input, Textarea } from '../components/ui'
import { Plus, Trash2, ChevronDown, ChevronRight, ShieldCheck, ShieldX } from 'lucide-react'

const actionColors: Record<string, string> = {
  allow: 'green', deny: 'red', escalate: 'purple', redact: 'yellow',
}

export default function Policies() {
  const { data: policies, isLoading } = usePolicies()
  const createPolicy = useCreatePolicy()
  const deletePolicy = useDeletePolicy()

  const [showCreate, setShowCreate] = useState(false)
  const [expanded, setExpanded] = useState<string | null>(null)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [rulesJson, setRulesJson] = useState(JSON.stringify([{
    id: 'rule-1', conditions: { tool_name: { eq: 'email_send' } }, action: 'deny', priority: 10,
  }], null, 2))
  const [jsonError, setJsonError] = useState('')

  const handleCreate = async () => {
    try {
      const rules = JSON.parse(rulesJson)
      setJsonError('')
      await createPolicy.mutateAsync({ name, description, rules })
      setShowCreate(false)
      setName('')
      setDescription('')
      setRulesJson('')
    } catch {
      setJsonError('Invalid JSON — check the rules format')
    }
  }

  if (isLoading) return <Spinner />

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Policy Bundles"
        action={
          <Btn onClick={() => setShowCreate(true)}>
            <Plus size={14} /> New Policy Bundle
          </Btn>
        }
      />

      <p className="text-sm text-[#6b85b0]">
        Bundles are evaluated in ascending priority order. First matching rule wins. Default action is <strong className="text-emerald-400">allow</strong>.
      </p>

      {(!policies || policies.length === 0) ? (
        <Card><Empty message="No policy bundles. Create one to govern tool access." /></Card>
      ) : (
        <div className="space-y-3">
          {policies.map(bundle => (
            <Card key={bundle.id} className="p-0">
              {/* Header */}
              <div
                className="flex cursor-pointer items-center gap-3 px-5 py-4"
                onClick={() => setExpanded(expanded === bundle.id ? null : bundle.id)}
              >
                <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-indigo-600/20">
                  <ShieldCheck size={14} className="text-indigo-400" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="font-semibold text-white">{bundle.name}</p>
                  <p className="text-xs text-[#6b85b0] truncate">{bundle.description || 'No description'}</p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge color="blue">priority {bundle.priority}</Badge>
                  <Badge color={bundle.is_active ? 'green' : 'gray'}>{bundle.is_active ? 'active' : 'inactive'}</Badge>
                  <Badge color="gray">{bundle.rules.length} rule{bundle.rules.length !== 1 ? 's' : ''}</Badge>
                  <Btn size="sm" variant="ghost" onClick={e => { e.stopPropagation(); if (confirm('Delete?')) deletePolicy.mutate(bundle.id) }}>
                    <Trash2 size={11} />
                  </Btn>
                  {expanded === bundle.id ? <ChevronDown size={14} className="text-[#6b85b0]" /> : <ChevronRight size={14} className="text-[#6b85b0]" />}
                </div>
              </div>

              {/* Expanded rules */}
              {expanded === bundle.id && (
                <div className="border-t border-[#1e3054] px-5 py-4">
                  <p className="text-xs font-semibold text-[#6b85b0] uppercase mb-3">Rules</p>
                  <div className="space-y-2">
                    {bundle.rules.map((rule, i) => (
                      <div key={i} className="flex items-start gap-3 rounded-lg bg-[#141f35] p-3">
                        <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded bg-[#1e3054] text-[10px] font-bold text-[#6b85b0]">
                          {rule.priority}
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2 flex-wrap">
                            <code className="text-xs text-white font-mono">{rule.id}</code>
                            <Badge color={actionColors[rule.action] || 'gray'}>
                              {rule.action === 'deny' ? <ShieldX size={9} className="mr-0.5" /> : <ShieldCheck size={9} className="mr-0.5" />}
                              {rule.action}
                            </Badge>
                          </div>
                          <pre className="mt-1.5 text-[10px] text-[#6b85b0] whitespace-pre-wrap font-mono">
                            {JSON.stringify(rule.conditions, null, 2)}
                          </pre>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}

      <Modal open={showCreate} onClose={() => setShowCreate(false)} title="Create Policy Bundle">
        <div className="space-y-3">
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Name *</label>
            <Input placeholder="block-sensitive-tools" value={name} onChange={e => setName(e.target.value)} />
          </div>
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Description</label>
            <Input placeholder="What this policy does…" value={description} onChange={e => setDescription(e.target.value)} />
          </div>
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Rules (JSON array)</label>
            <Textarea
              className="font-mono text-xs h-40"
              value={rulesJson}
              onChange={e => setRulesJson(e.target.value)}
            />
            {jsonError && <p className="text-xs text-red-400 mt-1">{jsonError}</p>}
            <p className="text-[10px] text-[#6b85b0] mt-1">
              Conditions: <code className="text-blue-300">{`{"tool_name": {"eq": "email_send"}}`}</code>
              {' '} Actions: allow | deny | escalate | redact
            </p>
          </div>
          <div className="flex justify-end gap-2 pt-1">
            <Btn variant="outline" onClick={() => setShowCreate(false)}>Cancel</Btn>
            <Btn onClick={handleCreate} disabled={!name || createPolicy.isPending}>
              {createPolicy.isPending ? 'Creating…' : 'Create Bundle'}
            </Btn>
          </div>
        </div>
      </Modal>
    </div>
  )
}
