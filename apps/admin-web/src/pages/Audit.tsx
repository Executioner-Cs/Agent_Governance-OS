import { useState } from 'react'
import { useAuditEvents } from '../lib/hooks'
import { useAgents } from '../lib/hooks'
import { Card, SectionHeader, Spinner, Empty, Table, Th, Td, DecisionPill, Select } from '../components/ui'
import { ScrollText } from 'lucide-react'

const EVENT_TYPES = [
  '', 'tool_call.completed', 'tool_call.denied', 'tool_call.escalated',
  'tool_call.blocked.kill_switch', 'tool_call.blocked.sandbox',
  'kill_switch.activated', 'kill_switch.deactivated',
]

export default function Audit() {
  const { data: agents } = useAgents()
  const [agentFilter, setAgentFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')

  const { data: events, isLoading } = useAuditEvents(agentFilter || undefined, typeFilter || undefined)

  return (
    <div className="space-y-5">
      <SectionHeader title="Audit Log" />
      <p className="text-sm text-[#6b85b0] -mt-2">
        Immutable, hash-chained events. Every governance action is recorded here.
      </p>

      {/* Filters */}
      <Card className="py-3">
        <div className="flex items-center gap-3 flex-wrap">
          <div className="flex items-center gap-2">
            <label className="text-xs text-[#6b85b0]">Agent</label>
            <Select className="w-48" value={agentFilter} onChange={e => setAgentFilter(e.target.value)}>
              <option value="">All agents</option>
              {agents?.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
            </Select>
          </div>
          <div className="flex items-center gap-2">
            <label className="text-xs text-[#6b85b0]">Event type</label>
            <Select className="w-60" value={typeFilter} onChange={e => setTypeFilter(e.target.value)}>
              {EVENT_TYPES.map(t => <option key={t} value={t}>{t || 'All types'}</option>)}
            </Select>
          </div>
          <span className="text-xs text-[#6b85b0] ml-auto">{events?.length ?? 0} events</span>
        </div>
      </Card>

      {isLoading ? <Spinner /> : (
        <Card className="p-0">
          {(!events || events.length === 0) ? (
            <Empty message="No audit events match the filter." />
          ) : (
            <Table>
              <thead>
                <tr><Th>Time</Th><Th>Event</Th><Th>Agent</Th><Th>Tool</Th><Th>Decision</Th><Th>Data</Th></tr>
              </thead>
              <tbody>
                {events.map(ev => {
                  const agentName = agents?.find(a => a.id === ev.agent_id)?.name
                  const tool = (ev.event_data as Record<string, string>)?.tool_name
                  const decision = (ev.event_data as Record<string, string>)?.decision
                  return (
                    <tr key={ev.id} className="hover:bg-[#141f35] group">
                      <Td className="text-xs text-[#6b85b0] font-mono whitespace-nowrap">
                        {new Date(ev.occurred_at).toLocaleString()}
                      </Td>
                      <Td><DecisionPill decision={ev.event_type} /></Td>
                      <Td>
                        {agentName
                          ? <span className="text-white text-xs">{agentName}</span>
                          : <span className="text-[#6b85b0] text-xs font-mono">{ev.agent_id?.slice(0, 10) || '—'}</span>}
                      </Td>
                      <Td>
                        {tool ? <code className="text-xs text-blue-300 font-mono">{tool}</code> : <span className="text-[#6b85b0]">—</span>}
                      </Td>
                      <Td>
                        {decision ? <DecisionPill decision={decision} /> : <span className="text-[#6b85b0]">—</span>}
                      </Td>
                      <Td>
                        <details className="group/details">
                          <summary className="cursor-pointer text-[10px] text-[#6b85b0] hover:text-white select-none">
                            <ScrollText size={10} className="inline mr-1" /> view
                          </summary>
                          <pre className="mt-1 text-[9px] text-[#6b85b0] font-mono whitespace-pre-wrap max-w-xs">
                            {JSON.stringify(ev.event_data, null, 2)}
                          </pre>
                        </details>
                      </Td>
                    </tr>
                  )
                })}
              </tbody>
            </Table>
          )}
        </Card>
      )}
    </div>
  )
}
