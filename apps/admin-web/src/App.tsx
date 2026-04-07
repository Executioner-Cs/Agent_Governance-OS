import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Agents from './pages/Agents'
import Tools from './pages/Tools'
import Policies from './pages/Policies'
import Gateway from './pages/Gateway'
import Workflows from './pages/Workflows'
import Audit from './pages/Audit'
import KillSwitch from './pages/KillSwitch'
import Incidents from './pages/Incidents'

const qc = new QueryClient({ defaultOptions: { queries: { staleTime: 5000, retry: 1 } } })

export default function App() {
  return (
    <QueryClientProvider client={qc}>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route index element={<Dashboard />} />
            <Route path="agents" element={<Agents />} />
            <Route path="tools" element={<Tools />} />
            <Route path="policies" element={<Policies />} />
            <Route path="gateway" element={<Gateway />} />
            <Route path="workflows" element={<Workflows />} />
            <Route path="audit" element={<Audit />} />
            <Route path="kill-switch" element={<KillSwitch />} />
            <Route path="incidents" element={<Incidents />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
