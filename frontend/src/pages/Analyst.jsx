import { useEffect, useRef, useState } from 'react'
import { Send, Sparkles, User, Loader2, RotateCcw } from 'lucide-react'
import { useData } from '../context.jsx'
import { PageHead, NoDataset } from '../ui.jsx'
import { ask, exploreDataset, SUGGESTIONS } from '../services/api.js'

import { isExplore } from '../services/presentation.js'
import ResultCharts from './ResultCharts.jsx'

function ResultTable({entry}) {
  const rows = entry.result?.rows ?? entry.result?.results ?? (entry.tool === 'missing_values' ? entry.result?.columns : null)
  if (entry.status !== 'success' || !Array.isArray(rows) || !rows.length) return null
  const cols = entry.result.rows && Array.isArray(entry.result.columns) ? entry.result.columns : Object.keys(rows[0])
  return <div className="overflow-auto max-h-80"><table className="text-xs w-full"><thead><tr>{cols.map(c => <th className="th" key={c}>{c}</th>)}</tr></thead><tbody>{rows.map((r,i) => <tr key={i}>{cols.map(c => <td className="p-2 border-t border-line" key={c}>{r[c] == null ? '—' : typeof r[c] === 'number' ? r[c].toLocaleString(undefined,{maximumSignificantDigits: 8}) : JSON.stringify(r[c])}</td>)}</tr>)}</tbody></table></div>
}

function Evidence({message}) {
  return <div className="space-y-2 mt-3">
    {(message.selected_insights ?? message.insights ?? []).map((item, i) => <div key={i} className="rounded border border-line p-2">
      <p>{item.message}</p>
      <details><summary className="cursor-pointer text-mute">Supporting evidence</summary>
        <pre className="overflow-auto whitespace-pre-wrap break-all text-xs">{JSON.stringify(item, null, 2)}</pre>
      </details>
    </div>)}
    {(message.results ?? []).map((entry, i) => <details key={i} className="border border-line rounded p-2">
      <summary className="cursor-pointer">Result {i + 1}: {entry.tool}</summary>
      <ResultTable entry={entry}/><pre className="max-h-80 overflow-auto text-xs">{JSON.stringify(entry, null, 2)}</pre>
    </details>)}
    {[...(message.errors ?? []), ...(message.insight_errors ?? [])].map((error, i) =>
      <p key={i} className="text-red-200">{typeof error === 'string' ? error : JSON.stringify(error)}</p>)}
  </div>
}

function Session({dataset}) {
  const [msgs, setMsgs] = useState([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [synthesize, setSynthesize] = useState(false)
  const lock = useRef(false)
  const end = useRef(null)
  const stored = dataset.source === 'backend' && Boolean(dataset.id)
  useEffect(() => { end.current?.scrollIntoView({behavior: 'smooth'}) }, [msgs, busy])
  const suggestions = [...SUGGESTIONS, ...dataset.profile.details.filter(c => c.type === 'number' && c.role !== 'identifier').slice(0, 3).map(c => `Average ${c.name}`)]

  async function send(question, automatic = false) {
    const q = (question ?? text).trim()
    if (!stored || lock.current || !q || q.length > 2000) return
    lock.current = true
    setBusy(true)
    setText('')
    setMsgs(m => [...m, {role: 'user', text: q}])
    try {
      const answer = (automatic || isExplore(q)) ? await exploreDataset(dataset) : await ask(q, dataset, synthesize)
      setMsgs(m => [...m, {...answer, role: 'ai'}])
    } catch (error) {
      setMsgs(m => [...m, {role: 'ai', error: true, text: error.message || 'Analysis failed.'}])
    } finally {
      lock.current = false
      setBusy(false)
    }
  }

  return <>
    <PageHead title="AI Analyst" sub={`Asking about ${dataset.name}`}>
      <button className="btn-ghost" disabled={busy} onClick={() => {setMsgs([]); setText('')}}><RotateCcw size={14}/> New session</button>
    </PageHead>
    <div className="card flex h-[62vh] flex-col">
      <div className="flex-1 space-y-5 overflow-y-auto p-5">
        {!stored && <p className="text-mute">Upload a CSV or XLSX file to enable live analysis. Local samples are not stored on the server.</p>}
        {msgs.length === 0 && stored && <div className="m-auto max-w-md pt-10 text-center">
          <Sparkles className="mx-auto mb-3 text-brand-soft"/>
          <h2 className="font-semibold">Ask a question about your data</h2>
          <p className="mt-1 text-sm text-mute">Live, read-only analysis of the stored dataset. Questions are independent, not conversational follow-ups.</p>
          <div className="mt-5 flex flex-wrap justify-center gap-2">
            {suggestions.map(s => <button key={s} className="btn-ghost !text-xs" disabled={busy} onClick={() => send(s)}>{s}</button>)}
          </div>
        </div>}
        {msgs.map((m,i) => m.role === 'user' ? <div key={i} className="flex justify-end gap-3"><div className="max-w-[75%] rounded-xl bg-brand/30 px-4 py-2.5 text-sm">{m.text}</div><User size={18}/></div> :
          <div key={i} className="flex gap-3"><Sparkles size={18} className="shrink-0 text-brand-soft"/><div className={`min-w-0 max-w-[90%] rounded-xl border px-4 py-3 text-sm ${m.error ? 'border-red-400/30 text-red-200' : 'border-line'}`}>
            {m.real && <div className="flex gap-2 mb-2"><span className="badge">Backend analysis</span><span>{m.status}</span></div>}
            <p className="whitespace-pre-wrap break-words">{m.text}</p><details className="mt-3"><summary className="cursor-pointer text-mute">View findings and supporting evidence</summary><Evidence message={m}/><ResultCharts results={m.results}/></details>
          </div></div>)}
        {busy && <div className="flex gap-2 text-mute"><Loader2 size={16} className="animate-spin"/> Analysing…</div>}
        <div ref={end}/>
      </div>
      <div className="flex flex-wrap gap-2 border-t border-line p-3">
        <label className="text-xs flex items-center gap-1"><input type="checkbox" checked={synthesize} disabled={busy} onChange={e => setSynthesize(e.target.checked)}/> AI-select findings</label><button className="btn-ghost" disabled={!stored || busy} onClick={() => send('Explore dataset', true)}>Explore dataset</button>
        <input className="input flex-1" aria-label="Question" placeholder="Ask about your dataset" maxLength={2000} disabled={!stored || busy} value={text} onChange={e => setText(e.target.value)} onKeyDown={e => {if(e.key === 'Enter') send()}}/>
        <button className="btn" disabled={!stored || busy || !text.trim()} onClick={() => send()}><Send size={16}/> Send</button>
      </div>
    </div>
  </>
}

export default function Analyst() {
  const {dataset} = useData()
  if (!dataset) return <><PageHead title="AI Analyst"/><NoDataset/></>
  return <Session key={`${dataset.id ?? dataset.name}:${dataset.loadedAt ?? ''}`} dataset={dataset}/>
}
