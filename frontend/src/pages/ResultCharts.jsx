import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'
import { recommendations, display } from '../services/presentation.js'
export default function ResultCharts({results}) {
  return <div className="space-y-4">{recommendations(results).map((c,i)=><section key={i} className="card p-3"><h3 className="text-sm font-semibold">{c.title}</h3><p className="text-xs text-mute">Source: result {c.index+1}</p><div style={{height:240}}><ResponsiveContainer><BarChart data={c.data}><CartesianGrid strokeOpacity={.15}/><XAxis dataKey="name" tick={{fontSize:10}}/><YAxis/><Tooltip formatter={display}/><Bar dataKey="value" fill="#a78bfa"/></BarChart></ResponsiveContainer></div></section>)}</div>
}
