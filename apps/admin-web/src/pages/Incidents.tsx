import { useIncidents } from '../lib/hooks'
import { useAgents } from '../lib/hooks'
import { Card, Badge, SectionHeader, Spinner, Empty, Table, Th, Td } from '../components/ui'
import { AlertTriangle } from 'lucide-react'

const severityColor: Record<string, string> = {
  critical: 'red', high: 'orange', medium: 'yellow', low: 'blue',
}
const statusColor: Record<string, string> = {
  open: 'red', investigating: 'yellow', resolved: 'green', closed: 'gray',
}

export default function Incidents() {
  const { data: incidents, isLoading } = useIncidents()
  const { data: agents } = useAgents()

  const open = incidents?.filter(i => i.status === 'open').length ?? 0

  return (
    <div className="space-y-5">
      <SectionHeader title="Incidents" />

      {open > 0 && (
        <div className="flex items-center gap-3 rounded-xl border border-orange-500/30 bg-orange-500/10 px-5 py-4">
          <AlertTriangle className="text-orange-400 shrink-0" size={20} />
          <p className="font-semibold text-orange-300">{open} open incident{open > 1 ? 's' : ''} require attention</p>
        </div>
      )}

      {isLoading ? <Spinner /> : (
        <Card className="p-0">
          {(!incidents || incidents.length === 0) ? (
            <Empty message="No incidents — governance is running clean." />
          ) : (
            <Table>
              <thead>
                <tr><Th>Severity</Th><Th>Title</Th><Th>Agent</Th><Th>Status</Th><Th>Created</Th></tr>
              </thead>
              <tbody>
                {incidents.map(inc => (
                  <tr key={inc.id} className="hover:bg-[#141f35]">
                    <Td><Badge color={severityColor[inc.severity] || 'gray'}>{inc.severity}</Badge></Td>
                    <Td>
                      <p className="text-white font-medium text-sm">{inc.title}</p>
                      {inc.description && <p className="text-xs text-[#6b85b0] truncate max-w-xs">{inc.description}</p>}
                    </Td>
                    <Td className="text-xs text-[#6b85b0]">
                      {inc.agent_id ? (agents?.find(a => a.id === inc.agent_id)?.name || inc.agent_id.slice(0, 12)) : '—'}
                    </Td>
                    <Td><Badge color={statusColor[inc.status] || 'gray'}>{inc.status}</Badge></Td>
                    <Td className="text-xs text-[#6b85b0]">{new Date(inc.created_at).toLocaleString()}</Td>
                  </tr>
                ))}
              </tbody>
            </Table>
          )}
        </Card>
      )}
    </div>
  )
}
