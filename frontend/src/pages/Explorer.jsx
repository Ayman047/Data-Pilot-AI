import { useMemo, useState } from 'react'
import { ArrowUpDown, Search, ChevronLeft, ChevronRight } from 'lucide-react'
import { useData } from '../context.jsx'
import { PageHead, NoDataset, Metric, Live, fmt } from '../ui.jsx'

const PAGE = 15
export default function Explorer() {
  const { dataset: ds } = useData()
  const [search, setSearch] = useState(''), [sort, setSort] = useState(null), [page, setPage] = useState(0), [tab, setTab] = useState('data')
  const rows = useMemo(() => {
    if (!ds) return []
    let r = ds.rows
    if (search) { const s = search.toLowerCase(); r = r.filter(x => ds.cols.some(c => String(x[c]).toLowerCase().includes(s))) }
    if (sort) { const num = ds.profile.details.find(d => d.name === sort.col).type === 'number'
      r = [...r].sort((a, b) => (num ? Number(a[sort.col]) - Number(b[sort.col]) : String(a[sort.col]).localeCompare(String(b[sort.col]))) * sort.dir) }
    return r
  }, [ds, search, sort])
  if (!ds) return <><PageHead title="Data Explorer" /><NoDataset /></>
  const p = ds.profile, pages = Math.max(1, Math.ceil(rows.length / PAGE)), d = Object.fromEntries(p.details.map(x => [x.name, x]))
  const dupKeys = new Set(), dupRows = new Set(); ds.rows.forEach(r => { const k = JSON.stringify(ds.cols.map(c => r[c])); dupKeys.has(k) ? dupRows.add(r) : dupKeys.add(k) })
  return (<>
    <PageHead title="Data Explorer" sub={ds.name}><Live /></PageHead>
    <div className="mb-6 grid gap-4 sm:grid-cols-3"><Metric label="Rows" value={fmt(p.rows)} /><Metric label="Columns" value={p.columns} /><Metric label="Duplicate rows" value={p.duplicates} /></div>
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
      <div className="flex gap-1">{[['data', 'Data'], ['columns', 'Columns & statistics']].map(([k, l]) => <button key={k} onClick={() => setTab(k)} className={tab === k ? 'btn-ghost !bg-white/10' : 'btn-ghost !border-transparent !bg-transparent text-mute'}>{l}</button>)}</div>
      {tab === 'data' && <div className="relative"><Search size={14} className="absolute left-3 top-3 text-mute" /><input className="input !pl-8" placeholder="Search all columns" value={search} onChange={e => { setSearch(e.target.value); setPage(0) }} /></div>}
    </div>
    {tab === 'data' ? (<div className="card overflow-hidden">
      <div className="overflow-x-auto"><table className="w-full"><thead className="bg-white/[.03]"><tr>{ds.cols.map(c => (
        <th key={c} className="th"><button className="flex items-center gap-1 hover:text-fg" onClick={() => setSort(s => s?.col === c ? { col: c, dir: -s.dir } : { col: c, dir: 1 })}>{c}<ArrowUpDown size={12} /></button><div className="font-normal opacity-60">{d[c].type}{d[c].missing ? ` · ${d[c].missing} missing` : ''}</div></th>))}</tr></thead>
        <tbody>{rows.slice(page * PAGE, page * PAGE + PAGE).map((r, i) => <tr key={i} className={dupRows.has(r) ? 'bg-amber-400/10' : ''}>{ds.cols.map(c => <td key={c} className="td">{r[c] === '' ? <span className="rounded bg-red-400/15 px-1.5 text-xs text-red-300">missing</span> : String(r[c])}</td>)}</tr>)}</tbody></table></div>
      {rows.length === 0 && <p className="p-8 text-center text-sm text-mute">No rows match "{search}".</p>}
      <div className="flex items-center justify-between border-t border-line p-3 text-sm text-mute"><span>{fmt(rows.length)} rows · highlighted rows are duplicates</span>
        <div className="flex items-center gap-2"><button className="btn-ghost !p-2" disabled={page === 0} onClick={() => setPage(page - 1)} aria-label="Previous page"><ChevronLeft size={16} /></button>Page {page + 1} of {pages}<button className="btn-ghost !p-2" disabled={page + 1 >= pages} onClick={() => setPage(page + 1)} aria-label="Next page"><ChevronRight size={16} /></button></div></div>
    </div>) : (<div className="card overflow-x-auto"><table className="w-full"><thead><tr>{['Column', 'Type', 'Missing', 'Unique', 'Min', 'Mean', 'Median', 'Max'].map(h => <th key={h} className="th">{h}</th>)}</tr></thead>
      <tbody>{p.details.map(x => <tr key={x.name}><td className="td font-medium">{x.name}</td><td className="td"><span className="badge">{x.type}</span></td><td className="td">{x.missing}</td><td className="td">{fmt(x.unique)}</td>
        {['min', 'mean', 'median', 'max'].map(k => <td key={k} className="td text-mute">{x.stats ? fmt(x.stats[k]) : '—'}</td>)}</tr>)}</tbody></table></div>)}
  </>)
}
