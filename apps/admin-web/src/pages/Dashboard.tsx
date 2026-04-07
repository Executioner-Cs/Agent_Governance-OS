import { useMonitoring } from '../lib/hooks'
import { StatCard, Card, Spinner, DecisionPill, StatusBadge } from '../components/ui'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from 'recharts'

// Explicit per-decision colors so allow/deny/escalate/redact are always visually distinct
const DECISION_COLORS: Record<string, string> = {
  allow:    '#10b981',  // emerald green
  deny:     '#ef4444',  // red
  escalate: '#a855f7',  // purple
  redact:   '#f59e0b',  // amber
}
const FALLBACK_COLORS = ['#3b82f6', '#6366f1', '#ec4899', '#14b8a6']

const TooltipStyle = {
  contentStyle: { background: '#0f1829', border: '1px solid #1e3054', borderRadius: 8, fontSize: 12 },
  labelStyle: { color: '#e2eaf8' },
  itemStyle: { color: '#93c5fd' },
}

export default function Dashboard() {
  const { data, isLoading, isError, error } = useMonitoring()

  if (isLoading) return <Spinner />
  if (isError) {
    return (
      <p className="text-center py-20 text-red-300">
        Failed to load dashboard data: {error instanceof Error ? error.message : 'Unknown error'}
      </p>
    )
  }
  if (!data) return <p className="text-center py-20 text-[#6b85b0]">No data — make sure the API is running at port 8001</p>

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <p className="text-sm text-[#6b85b0] mt-0.5">Live governance overview · last {data.window_hours}h</p>
      </div>

      {/* Stat row */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
        <StatCard label="Total Agents" value={data.total_agents} color="blue" />
        <StatCard label="Active" value={data.active_agents} color="green" />
        <StatCard label="Suspended" value={data.suspended_agents} color="yellow" />
        <StatCard label="Terminated" value={data.terminated_agents} color="red" />
        <StatCard label="Sandboxed" value={data.sandboxed_agents} color="orange" />
        <StatCard
          label="Total Events"
          value={data.recent_events.length}
          sub={`${data.window_hours}h window`}
          color="purple"
        />
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        {/* Decisions pie */}
        <Card>
          <p className="mb-3 text-sm font-semibold text-white">Policy Decisions</p>
          {data.decisions.length === 0 ? (
            <p className="py-8 text-center text-xs text-[#6b85b0]">No decisions yet</p>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={data.decisions}
                  dataKey="count"
                  nameKey="key"
                  cx="50%"
                  cy="50%"
                  outerRadius={72}
                  innerRadius={32}
                  paddingAngle={3}
                  label={({ cx: lx, cy: ly, midAngle: ma, outerRadius: or, name, value }) => {
                    const RAD = Math.PI / 180
                    const angle = ma ?? 0
                    const rx = (lx as number) + ((or as number) + 18) * Math.cos(-angle * RAD)
                    const ry = (ly as number) + ((or as number) + 18) * Math.sin(-angle * RAD)
                    return (
                      <text x={rx} y={ry} fill="#e2eaf8" textAnchor="middle" dominantBaseline="central" fontSize={11}>
                        {`${name} (${value})`}
                      </text>
                    )
                  }}
                  labelLine={false}
                >
                  {data.decisions.map((entry, i) => (
                    <Cell
                      key={i}
                      fill={DECISION_COLORS[entry.key] ?? FALLBACK_COLORS[i % FALLBACK_COLORS.length]}
                      stroke="transparent"
                    />
                  ))}
                </Pie>
                <Tooltip
                  {...TooltipStyle}
                  formatter={(value, name) => [value, name]}
                />
                <Legend
                  wrapperStyle={{ fontSize: 11 }}
                  formatter={(value) => (
                    <span style={{ color: DECISION_COLORS[value] ?? '#e2eaf8' }}>{value}</span>
                  )}
                />
              </PieChart>
            </ResponsiveContainer>
          )}
        </Card>

        {/* Tools touched bar */}
        <Card>
          <p className="mb-3 text-sm font-semibold text-white">Tools Touched</p>
          {data.tool_touches.length === 0 ? (
            <p className="py-8 text-center text-xs text-[#6b85b0]">No tool calls yet</p>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={data.tool_touches} layout="vertical">
                <XAxis type="number" tick={{ fontSize: 10, fill: '#6b85b0' }} axisLine={false} tickLine={false} />
                <YAxis type="category" dataKey="key" tick={{ fontSize: 10, fill: '#6b85b0' }} width={80} axisLine={false} tickLine={false} />
                <Tooltip {...TooltipStyle} />
                <Bar dataKey="count" fill="#3b82f6" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>

        {/* Data access bar */}
        <Card>
          <p className="mb-3 text-sm font-semibold text-white">Data Access Tags</p>
          {data.data_access.length === 0 ? (
            <p className="py-8 text-center text-xs text-[#6b85b0]">No data access logged</p>
          ) : (
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={data.data_access}>
                <XAxis dataKey="key" tick={{ fontSize: 10, fill: '#6b85b0' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 10, fill: '#6b85b0' }} axisLine={false} tickLine={false} />
                <Tooltip {...TooltipStyle} />
                <Bar dataKey="count" fill="#a855f7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>

      {/* Agent control states */}
      <Card>
        <p className="mb-4 text-sm font-semibold text-white">Agent Control States</p>
        {data.controls.length === 0 ? (
          <p className="py-4 text-center text-xs text-[#6b85b0]">No agents registered</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr>
                  {['Agent', 'Status', 'Sandbox', 'Kill-Blocked'].map(h => (
                    <th key={h} className="border-b border-[#1e3054] px-3 py-2 text-left text-xs font-semibold uppercase tracking-wider text-[#6b85b0]">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.controls.map(c => (
                  <tr key={c.agent_id} className="hover:bg-[#141f35]">
                    <td className="border-b border-[#1e3054]/50 px-3 py-2.5">
                      <p className="font-medium text-white">{c.agent_name}</p>
                      <p className="text-[10px] text-[#6b85b0] font-mono">{c.agent_id.slice(0, 12)}…</p>
                    </td>
                    <td className="border-b border-[#1e3054]/50 px-3 py-2.5"><StatusBadge status={c.status} /></td>
                    <td className="border-b border-[#1e3054]/50 px-3 py-2.5">
                      <span className={c.sandbox_mode ? 'text-orange-400 font-semibold' : 'text-[#6b85b0]'}>
                        {c.sandbox_mode ? '🔒 ON' : 'off'}
                      </span>
                    </td>
                    <td className="border-b border-[#1e3054]/50 px-3 py-2.5">
                      <span className={c.blocked_by_kill_switch ? 'text-red-400 font-semibold' : 'text-[#6b85b0]'}>
                        {c.blocked_by_kill_switch ? '🚫 BLOCKED' : '—'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Recent events feed */}
      <Card>
        <p className="mb-4 text-sm font-semibold text-white">Live Event Feed</p>
        <div className="space-y-1.5 max-h-72 overflow-y-auto">
          {data.recent_events.length === 0 && <p className="text-center py-4 text-xs text-[#6b85b0]">No events</p>}
          {data.recent_events.map((ev, i) => (
            <div key={i} className="flex items-center gap-3 rounded-lg bg-[#141f35] px-3 py-2 text-xs">
              <span className="text-[#6b85b0] shrink-0 font-mono">{new Date(ev.occurred_at).toLocaleTimeString()}</span>
              <DecisionPill decision={ev.event_type} />
              {ev.tool_name && <span className="text-blue-300 font-mono">{ev.tool_name}</span>}
              {ev.decision && <span className="text-[#6b85b0]">→ {ev.decision}</span>}
              {ev.agent_id && <span className="text-[#6b85b0] ml-auto font-mono">{ev.agent_id.slice(0, 8)}</span>}
            </div>
          ))}
        </div>
      </Card>
    </div>
  )
}
