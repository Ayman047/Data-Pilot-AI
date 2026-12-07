import { NavLink, Route, Routes, Link } from 'react-router-dom'
import { LayoutDashboard, Upload, Table2, Sparkles, BarChart3, ShieldCheck, FileText, Settings as Cog } from 'lucide-react'
import { useData } from './context.jsx'
import Dashboard from './pages/Dashboard.jsx'
import UploadPage from './pages/Upload.jsx'
import Explorer from './pages/Explorer.jsx'
import Analyst from './pages/Analyst.jsx'
import Charts from './pages/Charts.jsx'
import Quality from './pages/Quality.jsx'
import Reports from './pages/Reports.jsx'
import Settings from './pages/Settings.jsx'

const nav = [
  ['/', 'Dashboard', LayoutDashboard], ['/upload', 'Upload', Upload], ['/explorer', 'Data Explorer', Table2],
  ['/analyst', 'AI Analyst', Sparkles], ['/charts', 'Visualizations', BarChart3], ['/quality', 'Data Quality', ShieldCheck],
  ['/reports', 'Reports', FileText], ['/settings', 'Settings', Cog]
]

export default function App() {
  const { dataset } = useData()
  return (
    <div className="flex min-h-screen">
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-line bg-ink/60 p-4 backdrop-blur md:flex">
        <Link to="/" className="mb-8 flex items-center gap-2 px-2">
          <span className="flex h-7 w-10 items-center justify-center gap-1.5 rounded-full border-2 border-brand-soft bg-brand/20"><i className="h-1.5 w-1.5 rounded-full bg-white" /><i className="h-1.5 w-1.5 rounded-full bg-white" /></span>
          <span className="text-lg font-semibold">DataPilot AI</span>
        </Link>
        <nav className="flex flex-col gap-1">
          {nav.map(([to, label, Icon]) => (
            <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition ${isActive ? 'border border-line bg-white/10 text-fg' : 'border border-transparent text-mute hover:bg-white/5 hover:text-fg'}`}>
              <Icon size={16} />{label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto rounded-lg border border-line bg-white/[.03] p-3 text-xs text-mute">
          {dataset ? <><div className="truncate font-medium text-fg">{dataset.name}</div>{dataset.profile.rows.toLocaleString()} rows, {dataset.profile.columns} columns</> : 'No dataset loaded'}
        </div>
      </aside>
      <div className="min-w-0 flex-1">
        <nav className="flex gap-1 overflow-x-auto border-b border-line p-2 md:hidden">
          {nav.map(([to, label]) => <NavLink key={to} to={to} end={to === '/'} className={({ isActive }) => `whitespace-nowrap rounded-lg px-3 py-1.5 text-xs ${isActive ? 'bg-white/10' : 'text-mute'}`}>{label}</NavLink>)}
        </nav>
        <main className="mx-auto max-w-6xl p-6 md:p-10">
          <Routes>
            <Route path="/" element={<Dashboard />} /><Route path="/upload" element={<UploadPage />} />
            <Route path="/explorer" element={<Explorer />} /><Route path="/analyst" element={<Analyst />} />
            <Route path="/charts" element={<Charts />} /><Route path="/quality" element={<Quality />} />
            <Route path="/reports" element={<Reports />} /><Route path="/settings" element={<Settings />} />
          </Routes>
        </main>
      </div>
    </div>
  )
}
