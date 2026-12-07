export const finite = v => typeof v === 'number' && Number.isFinite(v)
export const display = v => finite(v) ? new Intl.NumberFormat('en-US', {maximumSignificantDigits: 8}).format(v) : v == null ? '—' : String(v)
export const isExplore = q => /^(?:explore (?:the )?dataset|automatic (?:exploration|analysis)|summarize (?:the )?most important insights)[.!?]?$/i.test(q.trim())
export function recommendations(results = []) {
  const charts = []
  for (const [index, e] of results.entries()) {
    if (e.status !== 'success') continue
    const r = e.result ?? {}, add = (title, data) => { if (data.length) charts.push({title, data, index}) }
    if (e.tool === 'category_frequency') add(`Frequency: ${r.column} (returned categories)`, (r.results ?? []).filter(x => finite(x.count)).map(x => ({name: String(x.value), value:x.count})))
    if (e.tool === 'grouped_aggregation') add(`${r.aggregation} of ${r.value_column} by ${r.group_column} (returned groups)`, (r.rows ?? []).filter(x => finite(x.result)).map(x => ({name:String(x.group_value),value:x.result})))
    if (e.tool === 'descriptive_statistics' && finite(e.before_result?.mean) && finite(r.mean)) add(`Mean of ${r.column}: before / after`, [{name:'Before',value:e.before_result.mean},{name:'After',value:r.mean}])
    if (e.tool === 'dataset_summary') add('Missing cells by column (first 20 affected)', (r.details ?? []).filter(x => finite(x.missing) && x.missing > 0).slice(0,20).map(x => ({name:x.name,value:x.missing})))
  }
  return charts.slice(0,12)
}
export function chartData(rows, type, x, y, agg) {
  const present = v => v !== null && v !== undefined && v !== ''
  if (type === 'Scatter') return rows.filter(r => finite(r[x]) && finite(r[y])).slice(0,600).map(r => ({x:r[x],y:r[y]}))
  if (type === 'Histogram') {
    const v = rows.map(r=>r[y]).filter(finite); if (!v.length) return []
    let lo=v[0], hi=v[0]; for(const n of v){lo=Math.min(lo,n);hi=Math.max(hi,n)}
    if(lo===hi) return [{name:display(lo),value:v.length}]
    const w=(hi-lo)/10; if(!finite(w)||w===0) return []
    const bins=Array.from({length:10},(_,i)=>({name:`${display(lo+i*w)} – ${display(lo+(i+1)*w)}`,value:0})); for(const n of v) bins[Math.min(9,Math.max(0,Math.floor((n-lo)/w)))].value++; return bins
  }
  const groups=new Map(); for(const r of rows){if(!present(r[x]) || (agg!=='count'&&!finite(r[y])))continue; const k=String(r[x]); const g=groups.get(k)??{sum:0,n:0};g.n++;if(agg!=='count')g.sum+=r[y];groups.set(k,g)}
  return [...groups].map(([name,g])=>({name,value:agg==='count'?g.n:agg==='mean'?g.sum/g.n:g.sum})).filter(r=>finite(r.value)).sort((a,b)=>type==='Line'?a.name.localeCompare(b.name):b.value-a.value).slice(0,15)
}
export function reportText(ds, response) {
  const p=ds.profile
  return [`Dataset report: ${ds.name}`,`Exploration status: ${response.status}`,`Rows: ${p.rows}; columns: ${p.columns}; duplicates: ${p.duplicates}; missing cells: ${p.missingTotal}`, '', 'Findings', ...(response.insights??[]).map(i=>`- ${i.message}`), '', 'Execution errors', ...(response.errors??[]).map(e=>JSON.stringify(e)), '', 'Evidence: see JSON export.'].join('\n')
}
