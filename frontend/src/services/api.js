
// ============================================================================
// DataPilot AI - SERVICE LAYER
//
// BACKEND: Dataset upload, storage, retrieval, deletion and profiling
// LOCAL: Sample data, correlation, CSV export, deduplication
// MOCK: Demo sessions and reports
// ============================================================================

export const MAX_MB = 25


// ============================================================================
// SHARED API REQUEST HANDLER
// ============================================================================

async function apiRequest(url, options = {}) {

  let response

  try {

    response = await fetch(url, options)

  } catch {

    throw new Error(
      'Cannot connect to the backend. Make sure FastAPI is running.'
    )

  }

  if (!response.ok) {

    const error = await response.json().catch(() => null)

    const err = new Error(
      typeof error?.detail === 'string'
        ? error.detail
        : `Request failed (HTTP ${response.status}).`
    )

    err.status = response.status

    throw err

  }

  return await response.json()

}


// ============================================================================
// NORMALIZE DATASET RESPONSE
// ============================================================================

function normalizeDataset(data) {

  if (
    !data ||
    typeof data.id !== 'string' ||
    !Array.isArray(data.cols) ||
    !Array.isArray(data.rows) ||
    !data.profile ||
    !Array.isArray(data.profile.details)
  ) {

    throw new Error(
      'Invalid dataset response received from the backend.'
    )

  }

  return {
    id: data.id,
    name: data.name,
    size: data.size,
    cols: data.cols,
    rows: data.rows,
    createdAt: data.created_at,
    loadedAt: Date.now(),
    profile: data.profile,
    source: 'backend'
  }

}


// ============================================================================
// DATASET UPLOAD
// ============================================================================

export async function parseFile(file) {

  const ext = file.name.split('.').pop().toLowerCase()

  if (!['csv', 'xlsx'].includes(ext)) {

    throw new Error(
      `".${ext}" files are not supported. Upload a .csv or .xlsx file.`
    )

  }

  if (file.size > MAX_MB * 1024 * 1024) {

    throw new Error(
      `This file is ${(file.size / 1048576).toFixed(1)} MB. The limit is ${MAX_MB} MB.`
    )

  }

  const formData = new FormData()

  formData.append('file', file)

  const data = await apiRequest('/api/datasets', {
    method: 'POST',
    body: formData
  })

  return normalizeDataset(data)

}


// ============================================================================
// LIST STORED DATASETS
// ============================================================================

export async function listDatasets() {

  const data = await apiRequest('/api/datasets')

  if (!Array.isArray(data.datasets)) {

    throw new Error('Invalid dataset list received from the backend.')

  }

  return data.datasets

}


// ============================================================================
// RETRIEVE A STORED DATASET
// ============================================================================

export async function getDataset(id) {

  if (!id) {
    throw new Error('Dataset ID is required.')
  }

  const data = await apiRequest(
    `/api/datasets/${encodeURIComponent(id)}`
  )

  return normalizeDataset(data)

}


// ============================================================================
// DELETE A STORED DATASET
// ============================================================================

export async function deleteDataset(id) {

  if (!id) {
    throw new Error('Dataset ID is required.')
  }

  return await apiRequest(
    `/api/datasets/${encodeURIComponent(id)}`,
    {
      method: 'DELETE'
    }
  )

}




// ============================================================================
// LOCAL PROFILER
// Used for built-in sample data and local data operations.
// Uploaded datasets use the Python profiler instead.
// ============================================================================

const isMissing = v => v === '' || v == null

const q = (s, p) => {
  const i = (s.length - 1) * p
  const lo = Math.floor(i)

  return s[lo] + (s[Math.ceil(i)] - s[lo]) * (i - lo)
}


export function profileData(rows, cols) {

  const seen = new Set()
  let duplicates = 0

  rows.forEach(r => {

    const k = JSON.stringify(cols.map(c => r[c]))

    if (seen.has(k)) {
      duplicates++
    } else {
      seen.add(k)
    }

  })

  const details = cols.map(name => {

    const present = rows
      .map(r => r[name])
      .filter(v => !isMissing(v))

    const numeric =
      present.length > 0 &&
      present.every(v => Number.isFinite(Number(v)))

    const date =
      !numeric &&
      present.length > 0 &&
      present.every(
        v => /[-/]/.test(String(v)) && !isNaN(Date.parse(v))
      )

    const d = {
      name,
      type: numeric ? 'number' : date ? 'date' : 'text',
      missing: rows.length - present.length,
      unique: new Set(present).size
    }

    if (numeric) {

      const s = present.map(Number).sort((a, b) => a - b)
      const n = s.length

      const mean = s.reduce((a, b) => a + b, 0) / n

      const q1 = q(s, 0.25)
      const q3 = q(s, 0.75)
      const iqr = q3 - q1

      d.stats = {
        min: s[0],
        max: s[n - 1],
        mean,
        median: q(s, 0.5),
        std: Math.sqrt(
          s.reduce((a, b) => a + (b - mean) ** 2, 0) / n
        )
      }

      d.outliers = s.filter(
        v => v < q1 - 1.5 * iqr || v > q3 + 1.5 * iqr
      ).length

    } else if (!date) {

      d.inconsistent =
        d.unique -
        new Set(
          present.map(v => String(v).trim().toLowerCase())
        ).size

      d.padded = present.filter(
        v => String(v) !== String(v).trim()
      ).length

    }

    return d

  })

  return {
    rows: rows.length,
    columns: cols.length,
    duplicates,
    missingTotal: details.reduce((a, d) => a + d.missing, 0),
    details
  }

}


// ============================================================================
// CORRELATION
// ============================================================================

export function correlation(rows, a, b) {

  // Exclude missing values before converting to numbers
  const p = rows
    .filter(r => !isMissing(r[a]) && !isMissing(r[b]))
    .map(r => [Number(r[a]), Number(r[b])])
    .filter(
      ([x, y]) => Number.isFinite(x) && Number.isFinite(y)
    )

  const n = p.length

  if (n < 2) return null

  const mx = p.reduce((s, v) => s + v[0], 0) / n
  const my = p.reduce((s, v) => s + v[1], 0) / n

  let sxy = 0
  let sxx = 0
  let syy = 0

  p.forEach(([x, y]) => {

    sxy += (x - mx) * (y - my)
    sxx += (x - mx) ** 2
    syy += (y - my) ** 2

  })

  return sxx && syy
    ? sxy / Math.sqrt(sxx * syy)
    : null

}


// ============================================================================
// CSV EXPORT
// ============================================================================

export function toCSV(rows, cols) {

  const esc = v => {

    const s = String(v ?? '')

    return /[",\n\r]/.test(s)
      ? `"${s.replace(/"/g, '""')}"`
      : s

  }

  return [
    cols.map(esc).join(','),
    ...rows.map(
      r => cols.map(c => esc(r[c])).join(',')
    )
  ].join('\n')

}


export function download(name, text, type = 'text/csv') {

  const url = URL.createObjectURL(
    new Blob([text], { type })
  )

  const a = document.createElement('a')

  a.href = url
  a.download = name

  document.body.appendChild(a)
  a.click()
  a.remove()

  setTimeout(() => URL.revokeObjectURL(url), 1000)

}


// ============================================================================
// LOCAL DEDUPLICATION
// ============================================================================

export function dedupe(rows, cols) {

  const seen = new Set()

  return rows.filter(r => {

    const k = JSON.stringify(cols.map(c => r[c]))

    if (seen.has(k)) {
      return false
    }

    seen.add(k)

    return true

  })

}


// ============================================================================
// BUILT-IN SAMPLE DATASET
// ============================================================================

export function sampleDataset() {

  const regions = [
    'North',
    'South',
    'East',
    'West'
  ]

  const prods = [
    'Laptop',
    'Phone',
    'Tablet',
    'Monitor',
    'Headset'
  ]

  let s = 7

  const rnd = () =>
    (s = (s * 16807) % 2147483647) / 2147483647

  const rows = Array.from({ length: 240 }, (_, i) => {

    const units = Math.ceil(rnd() * 30)
    const price = 80 + Math.round(rnd() * 900)

    return {

      order_id: 1000 + i,

      date: `2026-${String(1 + (i % 12)).padStart(2, '0')}-${String(1 + (i % 27)).padStart(2, '0')}`,

      region: i % 37 === 0
        ? 'north '
        : regions[Math.floor(rnd() * 4)],

      product: prods[Math.floor(rnd() * 5)],

      units,

      price,

      revenue: i === 17
        ? 98000
        : units * price,

      discount: i % 11 === 0
        ? ''
        : Math.round(rnd() * 20)

    }

  })

  rows.push({ ...rows[3] }, { ...rows[9] })

  const cols = Object.keys(rows[0])

  return {
    name: 'sample_sales.csv (built-in sample)',
    size: 0,
    cols,
    rows,
    loadedAt: Date.now(),
    profile: profileData(rows, cols),
    sample: true,
    source: 'local'
  }

}


// ============================================================================
// AI ANALYST
// Live stored-dataset analysis.
// ============================================================================

export const SUGGESTIONS = ['Summarize the dataset', 'Are there any missing values?']

function storedDataset(ds) {
  if (ds?.source !== 'backend' || !ds.id) {
    throw new Error('Upload a stored CSV or XLSX dataset before running the agent.')
  }
  return `/api/datasets/${encodeURIComponent(ds.id)}`
}

export async function ask(question, ds, synthesize = false) {
  const data = await apiRequest(`${storedDataset(ds)}/agent`, {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({question, synthesize})
  })
  if (typeof data.answer !== 'string' || data.dataset_id !== ds.id) {
    throw new Error('Invalid analytical response.')
  }
  return {...data, real: true, text: data.answer, results: data.tool_results ?? []}
}

export async function exploreDataset(ds) {
  const data = await apiRequest(`${storedDataset(ds)}/explore`, {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({budget: 24, insight_limit: 20})
  })
  if (data.dataset_id !== ds.id || !Array.isArray(data.results)) {
    throw new Error('Invalid exploration response.')
  }
  return {...data, real: true, text: `Exploration: ${data.status}. ${data.results.length} operations completed.`}
}

// ============================================================================
// BACKEND STATUS
// ============================================================================

export async function getBackendStatus() {

  try {

    const r = await fetch('/api/health')

    if (!r.ok) {
      throw new Error('Backend unavailable')
    }

    return {
      backend: true,
      ...(await r.json())
    }

  } catch {

    return {
      backend: false
    }

  }

}


// ============================================================================
// MOCK DASHBOARD CONTENT
// ============================================================================

export const DEMO_SESSIONS = [
  {
    t: 'Regional revenue comparison',
    d: 'sales_q3.csv'
  },
  {
    t: 'Churn drivers',
    d: 'customers.xlsx'
  },
  {
    t: 'Salary by department',
    d: 'hr_2026.csv'
  }
]


export const DEMO_REPORTS = [
  {
    t: 'Q3 sales summary',
    d: 'Mar 2026'
  },
  {
    t: 'Customer data quality audit',
    d: 'Feb 2026'
  }
]
