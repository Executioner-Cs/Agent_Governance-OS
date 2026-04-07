import { NavLink, Outlet } from 'react-router-dom'
import {
  LayoutDashboard, Bot, Wrench, ShieldCheck, Zap,
  GitBranch, ScrollText, Skull, AlertTriangle,
} from 'lucide-react'
import clsx from 'clsx'

const nav = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/agents', label: 'Agents', icon: Bot },
  { to: '/tools', label: 'Tools', icon: Wrench },
  { to: '/policies', label: 'Policies', icon: ShieldCheck },
  { to: '/gateway', label: 'Gateway Simulator', icon: Zap },
  { to: '/workflows', label: 'Workflows', icon: GitBranch },
  { to: '/audit', label: 'Audit Log', icon: ScrollText },
  { to: '/kill-switch', label: 'Kill Switch', icon: Skull },
  { to: '/incidents', label: 'Incidents', icon: AlertTriangle },
]

export default function Layout() {
  return (
    <div className="flex h-screen overflow-hidden bg-[#080e1a]">
      {/* Sidebar */}
      <aside className="flex w-56 shrink-0 flex-col border-r border-[#1e3054] bg-[#0a1220]">
        {/* Logo */}
        <div className="flex items-center gap-2.5 px-5 py-5 border-b border-[#1e3054]">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-blue-500 to-indigo-600">
            <ShieldCheck size={16} className="text-white" />
          </div>
          <div>
            <p className="text-sm font-bold text-white leading-none">Governance</p>
            <p className="text-[10px] text-[#6b85b0]">OS v0.1.0</p>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-0.5">
          {nav.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm transition-colors',
                  isActive
                    ? 'bg-blue-600/20 text-blue-300 font-medium'
                    : 'text-[#6b85b0] hover:bg-[#1e3054] hover:text-white'
                )
              }
            >
              <Icon size={15} />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Tenant indicator */}
        <div className="border-t border-[#1e3054] px-4 py-3">
          <p className="text-[10px] text-[#6b85b0] uppercase tracking-widest mb-0.5">Tenant</p>
          <p className="text-xs font-medium text-white">acme</p>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-y-auto p-6">
        <Outlet />
      </main>
    </div>
  )
}
