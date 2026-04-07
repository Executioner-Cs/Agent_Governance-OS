import { useState } from 'react'
import { useKillSwitches, useActivateKillSwitch, useDeactivateKillSwitch, useAgents } from '../lib/hooks'
import { Card, Btn, Badge, SectionHeader, Spinner, Empty, Table, Th, Td, Modal, Select, Input } from '../components/ui'
import { Skull, ShieldOff, AlertTriangle } from 'lucide-react'

export default function KillSwitch() {
  const { data: switches, isLoading } = useKillSwitches(false)
  const { data: agents } = useAgents()
  const activateSwitch = useActivateKillSwitch()
  const deactivateSwitch = useDeactivateKillSwitch()

  const [showActivate, setShowActivate] = useState(false)
  const [scope, setScope] = useState<'global' | 'tenant' | 'agent'>('agent')
  const [targetId, setTargetId] = useState('')
  const [reason, setReason] = useState('')

  const handleActivate = async () => {
    await activateSwitch.mutateAsync({ scope, target_id: scope === 'agent' ? targetId : undefined, reason })
    setShowActivate(false)
    setReason('')
    setTargetId('')
  }

  const active = switches?.filter(s => s.is_active) ?? []
  const inactive = switches?.filter(s => !s.is_active) ?? []

  if (isLoading) return <Spinner />

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Kill Switch"
        action={
          <Btn variant="danger" onClick={() => setShowActivate(true)}>
            <Skull size={14} /> Activate Kill Switch
          </Btn>
        }
      />

      {/* Warning banner */}
      {active.length > 0 && (
        <div className="flex items-center gap-3 rounded-xl border border-red-500/30 bg-red-500/10 px-5 py-4">
          <AlertTriangle className="text-red-400 shrink-0" size={20} />
          <div>
            <p className="font-semibold text-red-300">{active.length} kill switch{active.length > 1 ? 'es' : ''} active</p>
            <p className="text-sm text-red-400/80">Tool calls from affected agents are currently blocked.</p>
          </div>
        </div>
      )}

      {/* Active */}
      <div>
        <p className="text-xs font-semibold uppercase text-[#6b85b0] mb-2">Active Switches</p>
        {active.length === 0 ? (
          <Card><Empty message="No active kill switches." /></Card>
        ) : (
          <div className="space-y-2">
            {active.map(sw => (
              <Card key={sw.id} className="border-red-500/30 bg-red-500/5">
                <div className="flex items-center gap-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-red-500/20">
                    <Skull size={16} className="text-red-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 flex-wrap">
                      <Badge color="red">scope: {sw.scope}</Badge>
                      {sw.target_id && (
                        <Badge color="orange">
                          {agents?.find(a => a.id === sw.target_id)?.name || sw.target_id.slice(0, 12)}
                        </Badge>
                      )}
                      <Badge color="red">ACTIVE</Badge>
                    </div>
                    <p className="text-xs text-[#6b85b0] mt-1">{sw.reason}</p>
                    <p className="text-[10px] text-[#6b85b0] mt-0.5">
                      Activated {new Date(sw.activated_at).toLocaleString()} by {sw.activated_by}
                    </p>
                  </div>
                  <Btn
                    size="sm"
                    variant="outline"
                    onClick={() => { if (confirm('Deactivate this kill switch?')) deactivateSwitch.mutate(sw.id) }}
                  >
                    <ShieldOff size={12} /> Deactivate
                  </Btn>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* History */}
      {inactive.length > 0 && (
        <div>
          <p className="text-xs font-semibold uppercase text-[#6b85b0] mb-2">History</p>
          <Card className="p-0">
            <Table>
              <thead>
                <tr><Th>Scope</Th><Th>Target</Th><Th>Reason</Th><Th>Activated</Th><Th>Deactivated</Th></tr>
              </thead>
              <tbody>
                {inactive.map(sw => (
                  <tr key={sw.id} className="hover:bg-[#141f35]">
                    <Td><Badge color="gray">{sw.scope}</Badge></Td>
                    <Td className="text-[#6b85b0] text-xs font-mono">
                      {sw.target_id ? (agents?.find(a => a.id === sw.target_id)?.name || sw.target_id.slice(0, 12)) : '—'}
                    </Td>
                    <Td className="text-[#6b85b0] text-xs max-w-xs truncate">{sw.reason}</Td>
                    <Td className="text-xs text-[#6b85b0]">{new Date(sw.activated_at).toLocaleString()}</Td>
                    <Td className="text-xs text-[#6b85b0]">
                      {sw.deactivated_at ? new Date(sw.deactivated_at).toLocaleString() : '—'}
                    </Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          </Card>
        </div>
      )}

      {/* Activate modal */}
      <Modal open={showActivate} onClose={() => setShowActivate(false)} title="Activate Kill Switch">
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 mb-4">
          <p className="text-sm font-semibold text-red-300">⚠ This will immediately block tool calls and suspend agents.</p>
        </div>
        <div className="space-y-3">
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Scope</label>
            <Select value={scope} onChange={e => setScope(e.target.value as 'agent' | 'tenant' | 'global')}>
              <option value="agent">Agent — target a single agent</option>
              <option value="tenant">Tenant — all agents in this tenant</option>
              <option value="global">Global — everything</option>
            </Select>
          </div>
          {scope === 'agent' && (
            <div>
              <label className="text-xs text-[#6b85b0] mb-1 block">Target Agent *</label>
              <Select value={targetId} onChange={e => setTargetId(e.target.value)}>
                <option value="">Select agent…</option>
                {agents?.map(a => <option key={a.id} value={a.id}>{a.name} ({a.status})</option>)}
              </Select>
            </div>
          )}
          <div>
            <label className="text-xs text-[#6b85b0] mb-1 block">Reason *</label>
            <Input placeholder="Suspicious activity detected…" value={reason} onChange={e => setReason(e.target.value)} />
          </div>
          <div className="flex justify-end gap-2 pt-1">
            <Btn variant="outline" onClick={() => setShowActivate(false)}>Cancel</Btn>
            <Btn
              variant="danger"
              onClick={handleActivate}
              disabled={!reason || (scope === 'agent' && !targetId) || activateSwitch.isPending}
            >
              <Skull size={13} />
              {activateSwitch.isPending ? 'Activating…' : 'Activate Kill Switch'}
            </Btn>
          </div>
        </div>
      </Modal>
    </div>
  )
}
