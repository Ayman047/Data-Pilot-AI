import { Link } from 'react-router-dom'
import { Sparkles, Upload, Database, MessageSquare, FileText } from 'lucide-react'
import { useData } from '../context.jsx'
import { PageHead, Metric, Demo, fmt } from '../ui.jsx'
import { DEMO_SESSIONS, DEMO_REPORTS } from '../services/api.js'

export default function Dashboard() {
  const { recents, stats, dataset } = useData()
  return (<>
    <PageHead title="Welcome to DataPilot AI" sub="Upload a dataset, check its quality, and ask questions in plain English. Your data stays on this computer.">
      <Link to="/upload" className="btn"><Upload size={16} />Upload dataset</Link>
      <Link to="/analyst" className="btn-ghost"><Sparkles size={16} />Open AI Analyst</Link>
    </PageHead>
    <div className="mb-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <Metric label="Datasets opened" value={fmt(stats.datasets)} />
      <Metric label="Rows processed" value={fmt(stats.rows)} />
      <Metric label="Analysis sessions" value="0" tag={<Demo>Not tracked yet</Demo>} />
      <Metric label="Reports generated" value="0" tag={<Demo>Not tracked yet</Demo>} />
    </div>
    <div className="grid gap-6 lg:grid-cols-2">
      <section className="card p-5">
        <h2 className="mb-4 flex items-center gap-2 font-semibold"><Database size={16} className="text-brand-soft" />Recent datasets</h2>
        {recents.length === 0 ? <p className="text-sm text-mute">Nothing yet. Datasets you upload will appear here.</p> :
          recents.map(r => <div key={r.name} className="flex justify-between border-t border-line py-3 text-sm first:border-0"><span className="truncate">{r.name}</span><span className="text-mute">{fmt(r.rows)} rows</span></div>)}
        {recents.length > 0 && !dataset && <p className="mt-2 text-xs text-mute">Files are not stored. Upload again to reopen one.</p>}
      </section>
      <section className="card p-5">
        <h2 className="mb-4 flex items-center gap-2 font-semibold"><MessageSquare size={16} className="text-brand-soft" />Recent analysis sessions <Demo /></h2>
        {DEMO_SESSIONS.map(s => <div key={s.t} className="flex justify-between border-t border-line py-3 text-sm first:border-0"><span>{s.t}</span><span className="text-mute">{s.d}</span></div>)}
      </section>
      <section className="card p-5">
        <h2 className="mb-4 flex items-center gap-2 font-semibold"><FileText size={16} className="text-brand-soft" />Recent reports <Demo /></h2>
        {DEMO_REPORTS.map(s => <div key={s.t} className="flex justify-between border-t border-line py-3 text-sm first:border-0"><span>{s.t}</span><span className="text-mute">{s.d}</span></div>)}
      </section>
      <section className="card p-5">
        <h2 className="mb-4 font-semibold">Shortcuts</h2>
        <div className="grid grid-cols-2 gap-2">
          {[['/explorer', 'Browse data'], ['/quality', 'Check quality'], ['/charts', 'Make a chart'], ['/reports', 'Build a report']].map(([to, l]) => <Link key={to} to={to} className="btn-ghost">{l}</Link>)}
        </div>
      </section>
    </div>
  </>)
}
