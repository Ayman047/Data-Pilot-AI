import { useState } from 'react'
import { Download, CheckCircle2, AlertTriangle } from 'lucide-react'
import { useData } from '../context.jsx'
import { PageHead, NoDataset, Metric, Live, Note, fmt } from '../ui.jsx'
import { dedupe, toCSV, download } from '../services/api.js'

export default function Quality() {
  const { dataset: ds } = useData(), [preview, setPreview] = useState(false)
  if (!ds) return <><PageHead title="Data Quality" /><NoDataset /></>
  const p = ds.profile, issues = []
  if (p.duplicates) issues.push(`${p.duplicates} duplicate rows`)
  p.details.forEach(d => {
    if (d.missing) issues.push(`${d.name}: ${d.missing} missing (${((d.missing / p.rows) * 100).toFixed(1)}%)`)
    if (d.outliers) issues.push(`${d.name}: ${d.outliers} possible outliers`)
    if (d.inconsistent) issues.push(`${d.name}: ${d.inconsistent} values differ only by case or spacing`)
    if (d.padded) issues.push(`${d.name}: ${d.padded} values with extra spaces`)
  })
  const cleaned = dedupe(ds.rows, ds.cols)
  return (<>
    <PageHead title="Data Quality" sub="Problems found in your dataset. Nothing is changed unless you approve it, and your original data is never modified."><Live /></PageHead>
    <div className="mb-6 grid gap-4 sm:grid-cols-4"><Metric label="Missing cells" value={fmt(p.missingTotal)} /><Metric label="Duplicate rows" value={p.duplicates} />
      <Metric label="Possible outliers" value={p.details.reduce((a, d) => a + (d.outliers || 0), 0)} /><Metric label="Issues found" value={issues.length} /></div>
    <div className="grid gap-6 lg:grid-cols-[1fr_340px]">
      <div className="card overflow-x-auto"><table className="w-full"><thead><tr>{['Column', 'Type', 'Missing', 'Unique', 'Outliers', 'Format'].map(h => <th key={h} className="th">{h}</th>)}</tr></thead>
        <tbody>{p.details.map(d => <tr key={d.name}><td className="td font-medium">{d.name}</td><td className="td"><span className="badge">{d.type}</span></td>
          <td className={`td ${d.missing ? 'text-amber-300' : 'text-mute'}`}>{d.missing}</td><td className="td text-mute">{fmt(d.unique)}</td>
          <td className={`td ${d.outliers ? 'text-amber-300' : 'text-mute'}`}>{d.outliers ?? '—'}</td>
          <td className={`td ${d.inconsistent || d.padded ? 'text-amber-300' : 'text-mute'}`}>{d.inconsistent || d.padded ? 'Inconsistent' : 'OK'}</td></tr>)}</tbody></table></div>
      <div className="card p-5">
        <h2 className="mb-3 font-semibold">Suggested cleaning</h2>
        {issues.length === 0 ? <p className="flex gap-2 text-sm text-emerald-300"><CheckCircle2 size={16} />No issues found.</p> : (<>
          <ul className="mb-4 space-y-2 text-sm text-mute">{issues.map(i => <li key={i} className="flex gap-2"><AlertTriangle size={14} className="mt-0.5 shrink-0 text-amber-300" />{i}</li>)}</ul>
          {p.duplicates > 0 && (<div className="rounded-lg border border-line bg-white/[.03] p-3 text-sm">
            <p>Remove {p.duplicates} duplicate rows</p>
            {!preview ? <button className="btn-ghost mt-3 w-full" onClick={() => setPreview(true)}>Preview change</button> : (<>
              <p className="mt-2 text-xs text-mute">{fmt(ds.rows.length)} rows → {fmt(cleaned.length)} rows. Original stays untouched.</p>
              <button className="btn mt-3 w-full" onClick={() => download('cleaned_' + ds.name.replace(/\s*\(.*\)/, ''), toCSV(cleaned, ds.cols))}><Download size={14} />Approve and download cleaned CSV</button></>)}
          </div>)}
          <p className="mt-3 text-xs text-mute">Fixes for missing values, outliers and spacing come with the backend.</p></>)}
      </div>
    </div>
  </>)
}
