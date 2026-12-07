import { useState, useRef } from 'react'
import { useData } from '../context.jsx'
import { PageHead, NoDataset } from '../ui.jsx'
import { exploreDataset, download } from '../services/api.js'
import { reportText } from '../services/presentation.js'
import ResultCharts from './ResultCharts.jsx'
function Report({ds}) {
 const [result,setResult]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState(''); const lock=useRef(false)
 async function generate(){if(lock.current)return;lock.current=true;setBusy(true);setError('');setResult(null);try{setResult(await exploreDataset(ds))}catch(e){setError(e.message)}finally{lock.current=false;setBusy(false)}}
 const text=result?reportText(ds,result):''
 async function exportReport(format){
   if(lock.current || !result)return;lock.current=true;setBusy(true);setError('')
   try{
     const response=await fetch(`/api/reports/export/${format}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({dataset:ds.name,profile:ds.profile,...result})})
     if(!response.ok)throw new Error(`Export failed (HTTP ${response.status})`)
     const url=URL.createObjectURL(await response.blob());const a=document.createElement('a');a.href=url;a.download=`report.${format}`;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)
   }catch(e){setError(e.message)}finally{lock.current=false;setBusy(false)}
 }
 return <><PageHead title="Reports" sub="Grounded findings from stored data"><button className="btn" disabled={busy||ds.source!=='backend'} onClick={generate}>{busy?'Generating…':'Generate report'}</button></PageHead>{ds.source!=='backend'&&<p>Upload a stored dataset first.</p>}{error&&<p className="text-red-200">{error}</p>}{result&&<div className="card p-6 space-y-4"><div className="flex flex-wrap gap-2 print:hidden"><button className="btn-ghost" onClick={()=>download('report.txt',text,'text/plain')}>Text</button><button className="btn-ghost" onClick={()=>download('report.json',JSON.stringify({dataset:ds.name,profile:ds.profile,...result},null,2),'application/json')}>JSON evidence</button><button className="btn-ghost" disabled={busy} onClick={()=>exportReport('pdf')}>Download PDF</button><button className="btn-ghost" disabled={busy} onClick={()=>exportReport('csv')}>Download CSV report</button><button className="btn-ghost" onClick={()=>window.print()}>Print / Save PDF</button></div><pre className="whitespace-pre-wrap text-sm">{text}</pre><ResultCharts results={result.results}/></div>}</>
}
export default function Reports(){const {dataset:ds}=useData();return ds?<Report key={`${ds.id??ds.name}:${ds.loadedAt}`} ds={ds}/>:<><PageHead title="Reports"/><NoDataset/></>}
