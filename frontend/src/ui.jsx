import { Link } from 'react-router-dom'
import { Upload, Info } from 'lucide-react'

export const PageHead = ({ title, sub, children }) => (
  <div className="mb-8 flex flex-wrap items-end justify-between gap-4">
    <div><h1 className="text-3xl font-bold tracking-tight">{title}</h1>{sub && <p className="mt-2 max-w-xl text-sm text-mute">{sub}</p>}</div>
    <div className="flex gap-2">{children}</div>
  </div>
)
export const Demo = ({ children = 'Demo data' }) => <span className="rounded-full border border-brand-soft/40 bg-brand/15 px-2 py-0.5 text-xs text-brand-soft">{children}</span>
export const Live = () => <span className="rounded-full border border-emerald-400/30 bg-emerald-400/10 px-2 py-0.5 text-xs text-emerald-300">Computed in browser</span>

export const NoDataset = () => (
  <div className="card mx-auto max-w-lg p-10 text-center">
    <Upload className="mx-auto mb-4 text-brand-soft" />
    <h2 className="text-lg font-semibold">No dataset loaded</h2>
    <p className="mt-2 text-sm text-mute">Upload a CSV or Excel file to use this page.</p>
    <Link to="/upload" className="btn mt-6">Upload a dataset</Link>
  </div>
)
export const Note = ({ children }) => (
  <p className="mb-6 flex items-start gap-2 rounded-lg border border-line bg-white/[.03] p-3 text-xs text-mute"><Info size={14} className="mt-0.5 shrink-0 text-brand-soft" />{children}</p>
)
export const Metric = ({ label, value, tag }) => (
  <div className="card p-5"><div className="flex items-center justify-between text-sm text-mute">{label}{tag}</div><div className="mt-2 text-3xl font-bold">{value}</div></div>
)
export const fmt = n => typeof n === 'number' ? n.toLocaleString(undefined, { maximumFractionDigits: 2 }) : n
export const bytes = n => n ? (n > 1048576 ? (n / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(n / 1024)) + ' KB') : 'built-in'
