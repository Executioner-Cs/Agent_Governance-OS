import { useState } from 'react'
import { useAgents, useTools } from '../lib/hooks'
import { gatewayApi } from '../lib/api'
import { Card, Btn, Select, Input, SectionHeader, Textarea } from '../components/ui'
import { Zap, CheckCircle, XCircle, AlertCircle } from 'lucide-react'

interface CallResult {
  status: number
  data: Record<string, unknown>
  elapsed: number
}

const presets = [
  { label: 'Allowed tool call', toolName: 'web_search', input: '{"query": "latest AI news"}' },
  { label: 'Blocked by policy (email)', toolName: 'email_send', input: '{"to": "user@example.com", "body": "Hello"}' },
  { label: 'PII access', toolName: 'db_lookup', input: '{"user_id": "u-123", "email": "a@b.com", "ssn": "123-45-6789"}' },
  { label: 'Financial access', toolName: 'payment_api', input: '{"card": "4111111111111111", "amount": 100}' },
]

export default function Gateway() {
  const { data: agents } = useAgents()
  const { data: tools } = useTools()

  const [agentId, setAgentId] = useState('')
  const [toolName, setToolName] = useState('web_search')
  const [inputJson, setInputJson] = useState('{"query": "latest AI news"}')
  const [result, setResult] = useState<CallResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [jsonError, setJsonError] = useState('')
  const [history, setHistory] = useState<(CallResult & { toolName: string; agentId: string })[]>([])

  const handleCall = async () => {
    if (!agentId) { setJsonError('Select an agent first'); return }
    let parsed: Record<string, unknown>
    try {
      parsed = JSON.parse(inputJson)
      setJsonError('')
    } catch {
      setJsonError('Invalid JSON')
      return
    }
    setLoading(true)
    try {
      const t0 = Date.now()
      const res = await gatewayApi.toolCall('acme', agentId, toolName, parsed)
      const elapsed = Date.now() - t0
      const r = { ...res, elapsed }
      setResult(r)
      setHistory(prev => [{ ...r, toolName, agentId }, ...prev.slice(0, 19)])
    } catch (error) {
      const fallback: CallResult = {
        status: 0,
        data: { code: 'client_error', detail: error instanceof Error ? error.message : 'Unexpected error' },
        elapsed: 0,
      }
      setResult(fallback)
      setHistory(prev => [{ ...fallback, toolName, agentId }, ...prev.slice(0, 19)])
    } finally {
      setLoading(false)
    }
  }

  const applyPreset = (p: typeof presets[0]) => {
    setToolName(p.toolName)
    setInputJson(p.input)
    setResult(null)
  }

  const statusIcon = result
    ? result.status === 200
      ? <CheckCircle className="text-emerald-400" size={20} />
      : result.status === 403
        ? <XCircle className="text-red-400" size={20} />
        : <AlertCircle className="text-yellow-400" size={20} />
    : null

  return (
    <div className="space-y-5">
      <SectionHeader title="Gateway Simulator" />
      <p className="text-sm text-[#6b85b0] -mt-2">
        Simulate tool calls through the full governance pipeline: kill-switch check → policy evaluation → sandbox check → audit.
      </p>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Left: request builder */}
        <div className="space-y-4">
          <Card>
            <p className="text-xs font-semibold uppercase text-[#6b85b0] mb-3">Quick Presets</p>
            <div className="flex flex-wrap gap-2">
              {presets.map(p => (
                <Btn key={p.label} size="sm" variant="outline" onClick={() => applyPreset(p)}>
                  {p.label}
                </Btn>
              ))}
            </div>
          </Card>

          <Card>
            <p className="text-xs font-semibold uppercase text-[#6b85b0] mb-3">Request</p>
            <div className="space-y-3">
              <div>
                <label className="text-xs text-[#6b85b0] mb-1 block">Agent *</label>
                <Select value={agentId} onChange={e => setAgentId(e.target.value)}>
                  <option value="">Select agent…</option>
                  {agents?.map(a => <option key={a.id} value={a.id}>{a.name} ({a.status})</option>)}
                </Select>
              </div>
              <div>
                <label className="text-xs text-[#6b85b0] mb-1 block">Tool Name</label>
                <div className="flex gap-2">
                  <Input
                    placeholder="web_search"
                    value={toolName}
                    onChange={e => setToolName(e.target.value)}
                    className="flex-1"
                  />
                  <Select className="w-44" value="" onChange={e => e.target.value && setToolName(e.target.value)}>
                    <option value="">Pick registered…</option>
                    {tools?.map(t => <option key={t.id} value={t.name}>{t.name}</option>)}
                  </Select>
                </div>
              </div>
              <div>
                <label className="text-xs text-[#6b85b0] mb-1 block">Input Data (JSON)</label>
                <Textarea
                  className="font-mono text-xs h-32"
                  value={inputJson}
                  onChange={e => setInputJson(e.target.value)}
                />
                {jsonError && <p className="text-xs text-red-400 mt-1">{jsonError}</p>}
              </div>
              <Btn onClick={handleCall} disabled={loading || !agentId} className="w-full justify-center">
                <Zap size={14} />
                {loading ? 'Executing…' : 'Execute Tool Call'}
              </Btn>
            </div>
          </Card>
        </div>

        {/* Right: result + history */}
        <div className="space-y-4">
          {/* Result */}
          <Card>
            <p className="text-xs font-semibold uppercase text-[#6b85b0] mb-3">Response</p>
            {!result ? (
              <div className="flex h-48 items-center justify-center text-sm text-[#6b85b0]">
                Hit execute to see the governance pipeline response
              </div>
            ) : (
              <div className="space-y-3">
                <div className="flex items-center gap-2">
                  {statusIcon}
                    <span className={`text-lg font-bold ${result.status === 200 ? 'text-emerald-400' : 'text-red-400'}`}>
                    {result.status}
                  </span>
                  <span className="text-xs text-[#6b85b0]">{result.elapsed}ms</span>
                  {'decision' in result.data && !!result.data.decision && (
                    <span className="ml-auto text-sm font-semibold text-blue-300">
                      decision: {String(result.data.decision)}
                    </span>
                  )}
                </div>
                {'code' in result.data && !!result.data.code && (
                  <div className="rounded-lg bg-red-500/10 border border-red-500/20 p-3">
                    <p className="text-xs font-bold text-red-300">{String(result.data.code)}</p>
                    <p className="text-xs text-red-200 mt-0.5">{'detail' in result.data ? String(result.data.detail) : ''}</p>
                    {'matched_rule_id' in result.data && !!result.data.matched_rule_id && <p className="text-xs text-[#6b85b0] mt-1">matched rule: {String(result.data.matched_rule_id)}</p>}
                  </div>
                )}
                {'audit_event_id' in result.data && !!result.data.audit_event_id && (
                  <p className="text-[10px] text-[#6b85b0] font-mono">audit: {String(result.data.audit_event_id)}</p>
                )}
                <pre className="overflow-x-auto rounded-lg bg-[#141f35] p-3 text-[10px] text-[#6b85b0] font-mono whitespace-pre-wrap max-h-40">
                  {JSON.stringify(result.data, null, 2)}
                </pre>
              </div>
            )}
          </Card>

          {/* History */}
          {history.length > 0 && (
            <Card>
              <p className="text-xs font-semibold uppercase text-[#6b85b0] mb-3">Call History</p>
              <div className="space-y-1.5 max-h-48 overflow-y-auto">
                {history.map((h, i) => (
                  <div key={i} className="flex items-center gap-2 rounded bg-[#141f35] px-2.5 py-1.5 text-xs">
                    <span className={h.status === 200 ? 'text-emerald-400' : 'text-red-400'}>
                      {h.status === 200 ? '✓' : '✗'}
                    </span>
                    <span className="font-mono text-blue-300">{h.toolName}</span>
                    {'code' in h.data && !!h.data.code && <span className="text-red-400">{String(h.data.code)}</span>}
                    {'decision' in h.data && !!h.data.decision && <span className="text-[#6b85b0]">→ {String(h.data.decision)}</span>}
                    <span className="text-[#6b85b0] ml-auto">{h.elapsed}ms</span>
                  </div>
                ))}
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}
