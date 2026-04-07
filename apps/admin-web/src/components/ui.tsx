import type { ReactNode, ButtonHTMLAttributes } from 'react'
import clsx from 'clsx'

// ── Card ─────────────────────────────────────────────────────────────────────
export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={clsx('rounded-xl border border-[#1e3054] bg-[#0f1829] p-5', className)}>
      {children}
    </div>
  )
}

// ── StatCard ──────────────────────────────────────────────────────────────────
export function StatCard({ label, value, sub, color = 'blue' }: { label: string; value: number | string; sub?: string; color?: string }) {
  const colors: Record<string, string> = {
    blue: 'text-blue-400', green: 'text-emerald-400', red: 'text-red-400',
    yellow: 'text-yellow-400', purple: 'text-purple-400', orange: 'text-orange-400',
  }
  return (
    <Card>
      <p className="text-xs text-[#6b85b0] uppercase tracking-widest mb-1">{label}</p>
      <p className={clsx('text-3xl font-bold', colors[color] || colors.blue)}>{value}</p>
      {sub && <p className="text-xs text-[#6b85b0] mt-1">{sub}</p>}
    </Card>
  )
}

// ── Badge ─────────────────────────────────────────────────────────────────────
export function Badge({ children, color = 'blue' }: { children: ReactNode; color?: string }) {
  const c: Record<string, string> = {
    blue: 'bg-blue-500/15 text-blue-300 border-blue-500/30',
    green: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    red: 'bg-red-500/15 text-red-300 border-red-500/30',
    yellow: 'bg-yellow-500/15 text-yellow-300 border-yellow-500/30',
    purple: 'bg-purple-500/15 text-purple-300 border-purple-500/30',
    gray: 'bg-slate-500/15 text-slate-300 border-slate-500/30',
    orange: 'bg-orange-500/15 text-orange-300 border-orange-500/30',
  }
  return (
    <span className={clsx('inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium', c[color] || c.blue)}>
      {children}
    </span>
  )
}

// ── StatusBadge ───────────────────────────────────────────────────────────────
export function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    active: 'green', suspended: 'yellow', terminated: 'red', killed: 'red',
    running: 'blue', queued: 'gray', paused: 'yellow', completed: 'green',
    cancelled: 'gray', failed: 'red', waiting_approval: 'purple',
  }
  return <Badge color={map[status] || 'gray'}>{status}</Badge>
}

// ── RiskBadge ─────────────────────────────────────────────────────────────────
export function RiskBadge({ tier }: { tier: string }) {
  const map: Record<string, string> = { low: 'green', medium: 'yellow', high: 'orange', critical: 'red' }
  return <Badge color={map[tier] || 'gray'}>{tier}</Badge>
}

// ── Button ────────────────────────────────────────────────────────────────────
interface BtnProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'danger' | 'ghost' | 'outline'
  size?: 'sm' | 'md'
}
export function Btn({ children, variant = 'primary', size = 'md', className, ...props }: BtnProps) {
  const v: Record<string, string> = {
    primary: 'bg-blue-600 hover:bg-blue-500 text-white',
    danger: 'bg-red-600/90 hover:bg-red-500 text-white',
    ghost: 'hover:bg-[#1e3054] text-[#6b85b0] hover:text-white',
    outline: 'border border-[#1e3054] hover:bg-[#1e3054] text-[#e2eaf8]',
  }
  const s: Record<string, string> = { sm: 'px-3 py-1.5 text-xs', md: 'px-4 py-2 text-sm' }
  return (
    <button className={clsx('inline-flex items-center gap-1.5 rounded-lg font-medium transition-colors disabled:opacity-40 disabled:cursor-not-allowed', v[variant], s[size], className)} {...props}>
      {children}
    </button>
  )
}

// ── Input ─────────────────────────────────────────────────────────────────────
export function Input({ className, ...props }: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input className={clsx('w-full rounded-lg border border-[#1e3054] bg-[#080e1a] px-3 py-2 text-sm text-[#e2eaf8] placeholder-[#6b85b0] focus:border-blue-500 focus:outline-none', className)} {...props} />
  )
}

// ── Textarea ──────────────────────────────────────────────────────────────────
export function Textarea({ className, ...props }: React.TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea className={clsx('w-full rounded-lg border border-[#1e3054] bg-[#080e1a] px-3 py-2 text-sm text-[#e2eaf8] placeholder-[#6b85b0] focus:border-blue-500 focus:outline-none resize-none', className)} {...props} />
  )
}

// ── Select ────────────────────────────────────────────────────────────────────
export function Select({ className, ...props }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={clsx('w-full rounded-lg border border-[#1e3054] bg-[#080e1a] px-3 py-2 text-sm text-[#e2eaf8] focus:border-blue-500 focus:outline-none', className)} {...props} />
  )
}

// ── Modal ─────────────────────────────────────────────────────────────────────
export function Modal({ open, onClose, title, children }: { open: boolean; onClose: () => void; title: string; children: ReactNode }) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div className="absolute inset-0 bg-black/70 backdrop-blur-sm" onClick={onClose} />
      <div className="relative w-full max-w-lg rounded-2xl border border-[#1e3054] bg-[#0f1829] p-6 shadow-2xl">
        <h2 className="mb-4 text-lg font-semibold text-white">{title}</h2>
        {children}
      </div>
    </div>
  )
}

// ── Table ─────────────────────────────────────────────────────────────────────
export function Table({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className="overflow-x-auto">
      <table className={clsx('w-full text-sm', className)}>{children}</table>
    </div>
  )
}
export function Th({ children }: { children: ReactNode }) {
  return <th className="border-b border-[#1e3054] px-3 py-2.5 text-left text-xs font-semibold uppercase tracking-wider text-[#6b85b0]">{children}</th>
}
export function Td({ children, className }: { children: ReactNode; className?: string }) {
  return <td className={clsx('border-b border-[#1e3054]/50 px-3 py-2.5 text-sm', className)}>{children}</td>
}

// ── SectionHeader ─────────────────────────────────────────────────────────────
export function SectionHeader({ title, action }: { title: string; action?: ReactNode }) {
  return (
    <div className="mb-5 flex items-center justify-between">
      <h1 className="text-xl font-semibold text-white">{title}</h1>
      {action}
    </div>
  )
}

// ── Empty ─────────────────────────────────────────────────────────────────────
export function Empty({ message = 'No data' }: { message?: string }) {
  return <p className="py-8 text-center text-sm text-[#6b85b0]">{message}</p>
}

// ── Spinner ───────────────────────────────────────────────────────────────────
export function Spinner() {
  return (
    <div className="flex h-40 items-center justify-center">
      <div className="h-8 w-8 animate-spin rounded-full border-2 border-[#1e3054] border-t-blue-500" />
    </div>
  )
}

// ── Pill ──────────────────────────────────────────────────────────────────────
export function DecisionPill({ decision }: { decision: string }) {
  const map: Record<string, string> = {
    allow: 'green', deny: 'red', escalate: 'purple', redact: 'yellow',
    'tool_call.completed': 'green', 'tool_call.denied': 'red',
    'tool_call.escalated': 'purple', 'tool_call.blocked.kill_switch': 'red',
    'tool_call.blocked.sandbox': 'orange', 'kill_switch.activated': 'red',
    'kill_switch.deactivated': 'green',
  }
  return <Badge color={map[decision] || 'gray'}>{decision}</Badge>
}
