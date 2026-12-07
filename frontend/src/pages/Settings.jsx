import { useEffect, useState } from 'react'
import { useData } from '../context.jsx'
import { PageHead, Demo } from '../ui.jsx'
import { getBackendStatus } from '../services/api.js'

export default function Settings() {
  const [st, setSt] = useState(null), { recents } = useData()
  const check = () => { setSt(null); getBackendStatus().then(setSt) }
  useEffect(check, [])
  const row = (k, v) => <div className="flex justify-between border-t border-line py-3 text-sm first:border-0"><span className="text-mute">{k}</span><span>{v}</span></div>
  const dot = ok => <span className="flex items-center gap-2"><i className={`h-2 w-2 rounded-full ${ok ? 'bg-emerald-400' : 'bg-red-400'}`} />{ok ? 'Connected' : 'Not connected'}</span>
  return (<>
    <PageHead title="Settings" sub="Status of the local AI system and application details."><button className="btn-ghost" onClick={check}>Recheck</button></PageHead>
    <div className="grid gap-6 lg:grid-cols-2">
      <section className="card p-5"><h2 className="mb-2 font-semibold">Local AI</h2>
        {row('Backend (FastAPI)', st ? dot(st.backend) : 'Checking…')}{row('Model', st?.model || <>Unknown</>)}{row('Ollama', st?.ollama ? dot(true) : st ? dot(false) : 'Checking…')}{row('Model available', st?.model_available == null ? 'Unknown' : st.model_available ? 'Yes' : 'No')}
        {st && !st.backend && <p className="mt-3 text-xs text-mute">Start the FastAPI server and recheck.</p>}</section>
      <section className="card p-5"><h2 className="mb-2 font-semibold">Application</h2>
        {row('Version', '0.1.0 (frontend)')}{row('Data processing', 'Backend analysis; browser visualizations')}{row('Recent datasets stored', recents.length)}
        <button className="btn-ghost mt-3" onClick={() => { localStorage.removeItem('dp_recents'); localStorage.removeItem('dp_stats'); location.reload() }}>Clear local history</button></section>
      <section className="card p-5 lg:col-span-2"><h2 className="mb-2 font-semibold">About DataPilot AI</h2>
        <p className="max-w-2xl text-sm leading-relaxed text-mute">DataPilot AI is a local data analyst. You upload a CSV or Excel file, it checks the data, draws charts, and answers questions using Pandas and DuckDB, with optional local Qwen3 assistance. No paid services are used.</p></section>
    </div>
  </>)
}
