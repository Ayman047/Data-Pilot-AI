
import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import {
  UploadCloud,
  FileSpreadsheet,
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Trash2,
  RefreshCw,
  FolderOpen,
  Database
} from 'lucide-react'

import { useData } from '../context.jsx'
import { PageHead, bytes, fmt } from '../ui.jsx'

import {
  parseFile,
  sampleDataset,
  MAX_MB
} from '../services/api.js'


export default function UploadPage() {

  const {
    dataset,
    setDataset,
    savedDatasets,
    restoring,
    storageError,
    refreshDatasets,
    openDataset,
    removeDataset
  } = useData()

  const nav = useNavigate()
  const input = useRef(null)
  const operationLock = useRef(false)

  const [state, setState] = useState('idle')
  const [error, setError] = useState('')
  const [over, setOver] = useState(false)

  const [openingId, setOpeningId] = useState(null)
  const [deletingId, setDeletingId] = useState(null)
  const [refreshing, setRefreshing] = useState(false)

  const busy =
    state === 'loading' ||
    openingId !== null ||
    deletingId !== null ||
    refreshing ||
    restoring


  // ==========================================================================
  // UPLOAD DATASET
  // ==========================================================================

  async function handle(file) {

    if (!file || busy || operationLock.current) return

    operationLock.current = true

    setState('loading')
    setError('')

    try {

      const ds = await parseFile(file)

      setDataset(ds)
      setState('done')

    } catch (e) {

      setError(e.message)
      setState('error')

    } finally {

      operationLock.current = false

      if (input.current) {
        input.current.value = ''
      }

    }

  }


  // ==========================================================================
  // OPEN SAVED DATASET
  // ==========================================================================

  async function handleOpen(id) {

    if (busy || operationLock.current) return

    operationLock.current = true

    setOpeningId(id)
    setError('')
    setState('idle')

    try {

      const ds = await openDataset(id)

      if (ds) {
        setState('done')
      }

    } catch (e) {

      setError(e.message)
      setState('error')

    } finally {

      setOpeningId(null)
      operationLock.current = false

    }

  }


  // ==========================================================================
  // DELETE SAVED DATASET
  // ==========================================================================

  async function handleDelete(item) {

    if (busy || operationLock.current) return

    const confirmed = window.confirm(
      `Permanently delete "${item.name}"?\n\n` +
      'This will remove the stored dataset from DataPilot AI. ' +
      'This action cannot be undone.'
    )

    if (!confirmed) return

    operationLock.current = true

    setDeletingId(item.id)
    setError('')

    try {

      await removeDataset(item.id)

      setState('idle')

    } catch (e) {

      setError(e.message)
      setState('error')

    } finally {

      setDeletingId(null)
      operationLock.current = false

    }

  }


  // ==========================================================================
  // REFRESH SAVED DATASETS
  // ==========================================================================

  async function handleRefresh() {

    if (busy || operationLock.current) return

    operationLock.current = true

    setRefreshing(true)
    setError('')

    try {

      await refreshDatasets()

    } catch (e) {

      setError(e.message)

    } finally {

      setRefreshing(false)
      operationLock.current = false

    }

  }


  // ==========================================================================
  // LOAD SAMPLE DATA
  // ==========================================================================

  function handleSample() {

    if (busy || operationLock.current) return

    setError('')
    setDataset(sampleDataset())
    setState('done')

  }


  // ==========================================================================
  // FORMAT UPLOAD TIMESTAMP
  // ==========================================================================

  function formatDate(value) {

    if (!value) return 'Unknown date'

    const date = new Date(value)

    if (Number.isNaN(date.getTime())) {
      return 'Unknown date'
    }

    return date.toLocaleString()

  }


  // ==========================================================================
  // PAGE
  // ==========================================================================

  return (

    <>

      <PageHead
        title="Upload a dataset"
        sub={`CSV or Excel (.xlsx), up to ${MAX_MB} MB. Uploaded datasets are processed and stored by the DataPilot AI backend.`}
      />


      {/* UPLOAD AREA */}

      <div

        onDragOver={e => {
          e.preventDefault()
          if (!busy) setOver(true)
        }}

        onDragLeave={() => setOver(false)}

        onDrop={e => {
          e.preventDefault()
          setOver(false)

          if (!busy) {
            handle(e.dataTransfer.files[0])
          }
        }}

        className={`card flex flex-col items-center px-6 py-16 text-center transition ${
          over
            ? 'border-brand-soft bg-brand/10'
            : 'border-dashed'
        }`}

      >

        {state === 'loading' ? (

          <Loader2
            className="animate-spin text-brand-soft"
            size={32}
          />

        ) : (

          <UploadCloud
            className="text-brand-soft"
            size={32}
          />

        )}

        <p className="mt-4 font-semibold">

          {state === 'loading'
            ? 'Uploading and analysing file…'
            : 'Drag a file here'}

        </p>

        <p className="mt-1 text-sm text-mute">
          or choose one from your computer
        </p>

        <div className="mt-6 flex gap-2">

          <button
            className="btn"
            onClick={() => input.current?.click()}
            disabled={busy}
          >
            Choose file
          </button>

          <button
            className="btn-ghost"
            onClick={handleSample}
            disabled={busy}
          >
            Load sample data
          </button>

        </div>

        <input
          ref={input}
          type="file"
          accept=".csv,.xlsx"
          hidden
          disabled={busy}
          onChange={e => handle(e.target.files[0])}
        />

      </div>


      {/* ERROR MESSAGE */}

      {(error || storageError) && (

        <div
          role="alert"
          className="mt-6 flex gap-3 rounded-xl border border-red-400/30 bg-red-400/10 p-4 text-sm text-red-200"
        >

          <AlertTriangle
            size={18}
            className="shrink-0"
          />

          {error || storageError}

        </div>

      )}


      {/* CURRENT DATASET PREVIEW */}

      {dataset && (

        <section className="card mt-6 p-5">

          <div className="flex flex-wrap items-center justify-between gap-3">

            <div className="flex items-center gap-3">

              <FileSpreadsheet className="text-brand-soft" />

              <div>

                <div className="font-semibold">
                  {dataset.name}
                </div>

                <div className="text-xs text-mute">

                  {bytes(dataset.size)}
                  {' · '}
                  {fmt(dataset.profile.rows)} rows
                  {' · '}
                  {dataset.profile.columns} columns

                </div>

              </div>

            </div>

            <span className="flex items-center gap-1 text-sm text-emerald-300">

              <CheckCircle2 size={16} />

              {dataset.sample
                ? 'Sample dataset'
                : 'Active dataset'}

            </span>

          </div>

          <div className="mt-4 overflow-x-auto">

            <table className="w-full">

              <thead>

                <tr>

                  {dataset.cols.map(c => (

                    <th key={c} className="th">
                      {c}
                    </th>

                  ))}

                </tr>

              </thead>

              <tbody>

                {dataset.rows.slice(0, 5).map((r, i) => (

                  <tr key={i}>

                    {dataset.cols.map(c => (

                      <td key={c} className="td">
                        {String(r[c] ?? '')}
                      </td>

                    ))}

                  </tr>

                ))}

              </tbody>

            </table>

          </div>

          <div className="mt-5 flex justify-end">

            <button
              className="btn"
              onClick={() => nav('/explorer')}
              disabled={busy}
            >
              Continue to analysis
            </button>

          </div>

        </section>

      )}


      {/* SAVED DATASETS */}

      <section className="card mt-6 p-5">

        <div className="flex flex-wrap items-center justify-between gap-3">

          <div className="flex items-center gap-3">

            <Database className="text-brand-soft" />

            <div>

              <h2 className="font-semibold">
                Saved datasets
              </h2>

              <p className="text-xs text-mute">

                {savedDatasets.length} stored datasets

              </p>

            </div>

          </div>

          <button
            className="btn-ghost flex items-center gap-2"
            onClick={handleRefresh}
            disabled={busy}
          >

            <RefreshCw
              size={16}
              className={refreshing ? 'animate-spin' : ''}
            />

            Refresh

          </button>

        </div>


        {/* LOADING STATE */}

        {restoring && (

          <div className="flex items-center justify-center gap-2 py-10 text-sm text-mute">

            <Loader2
              size={18}
              className="animate-spin"
            />

            Loading saved datasets…

          </div>

        )}


        {/* EMPTY STATE */}

        {!restoring && savedDatasets.length === 0 && (

          <div className="flex flex-col items-center py-10 text-center">

            <FolderOpen
              size={32}
              className="text-mute"
            />

            <p className="mt-3 font-medium">

              {storageError
                ? 'Unable to load saved datasets'
                : 'No saved datasets yet'}

            </p>

            <p className="mt-1 text-sm text-mute">

              {storageError
                ? 'Check the backend connection and refresh.'
                : 'Upload a CSV or Excel file to get started.'}

            </p>

          </div>

        )}


        {/* DATASET LIST */}

        {!restoring && savedDatasets.length > 0 && (

          <div className="mt-5 space-y-3">

            {savedDatasets.map(item => {

              const active = dataset?.id === item.id
              const opening = openingId === item.id
              const deleting = deletingId === item.id

              return (

                <div
                  key={item.id}
                  className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-white/10 p-4"
                >

                  <div className="flex min-w-0 items-center gap-3">

                    <FileSpreadsheet
                      size={24}
                      className="shrink-0 text-brand-soft"
                    />

                    <div className="min-w-0">

                      <div className="break-all font-medium">
                        {item.name}
                      </div>

                      <div className="mt-1 text-xs text-mute">

                        {bytes(item.size)}
                        {' · '}
                        {fmt(item.profile.rows)} rows
                        {' · '}
                        {item.profile.columns} columns

                      </div>

                      <div className="mt-1 text-xs text-mute">
                        Uploaded: {formatDate(item.created_at)}
                      </div>

                      {active && (

                        <div className="mt-2 flex items-center gap-1 text-xs text-emerald-300">

                          <CheckCircle2 size={13} />

                          Currently active

                        </div>

                      )}

                    </div>

                  </div>


                  {/* DATASET ACTIONS */}

                  <div className="flex items-center gap-2">

                    <button
                      className="btn-ghost flex items-center gap-2"
                      onClick={() => handleOpen(item.id)}
                      disabled={busy || active}
                    >

                      {opening ? (

                        <Loader2
                          size={16}
                          className="animate-spin"
                        />

                      ) : (

                        <FolderOpen size={16} />

                      )}

                      {opening
                        ? 'Opening…'
                        : active
                          ? 'Active'
                          : 'Open'}

                    </button>

                    <button
                      className="flex items-center gap-2 rounded-lg border border-red-400/30 bg-red-400/10 px-3 py-2 text-sm text-red-300 transition hover:bg-red-400/20 disabled:opacity-50"
                      onClick={() => handleDelete(item)}
                      disabled={busy}
                      title={`Delete ${item.name}`}
                    >

                      {deleting ? (

                        <Loader2
                          size={16}
                          className="animate-spin"
                        />

                      ) : (

                        <Trash2 size={16} />

                      )}

                      {deleting ? 'Deleting…' : 'Delete'}

                    </button>

                  </div>

                </div>

              )

            })}

          </div>

        )}

        <p className="mt-5 text-xs text-mute">

          Uploaded datasets are stored by the backend.
          Deleting a saved dataset permanently removes its
          stored file and metadata.

        </p>

      </section>

    </>

  )

}
