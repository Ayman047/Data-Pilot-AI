
import {
  createContext,
  useContext,
  useState,
  useEffect,
  useRef
} from 'react'

import {
  listDatasets,
  getDataset,
  deleteDataset
} from './services/api.js'


const Ctx = createContext(null)

export const useData = () => useContext(Ctx)


// ============================================================================
// LOCAL STORAGE HELPERS
// ============================================================================

function readStorage(key, fallback) {
  try {
    return JSON.parse(localStorage.getItem(key)) ?? fallback
  } catch {
    return fallback
  }
}


function writeStorage(key, value) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {}
}


// ============================================================================
// DATA PROVIDER
// ============================================================================

export function DataProvider({ children }) {

  const [dataset, setDs] = useState(null)

  const [recents, setRecents] = useState(
    () => readStorage('dp_recents', [])
  )

  const [stats, setStats] = useState(
    () => readStorage('dp_stats', {
      datasets: 0,
      rows: 0
    })
  )

  const [savedDatasets, setSavedDatasets] = useState([])

  const [restoring, setRestoring] = useState(true)

  const [storageError, setStorageError] = useState(null)

  const selectionVersion = useRef(0)

  const countedIds = useRef(
    new Set(readStorage('dp_counted_ids', []))
  )


  // ==========================================================================
  // FETCH SAVED DATASETS
  // ==========================================================================

  async function refreshDatasets() {

    try {

      const datasets = await listDatasets()

      setSavedDatasets(datasets)
      setStorageError(null)

      return datasets

    } catch (error) {

      setStorageError(error.message)

      throw error

    }

  }


  // ==========================================================================
  // SELECT DATASET
  // ==========================================================================

  function setDataset(ds) {

    selectionVersion.current += 1

    setDs(ds)

    writeStorage(
      'dp_active_dataset',
      ds?.id && !ds.sample ? ds.id : null
    )

    if (!ds || ds.sample) return

    setRecents(previous => [

      {
        id: ds.id,
        name: ds.name,
        rows: ds.profile.rows,
        cols: ds.profile.columns,
        at: ds.loadedAt
      },

      ...previous.filter(item =>
        ds.id && item.id
          ? item.id !== ds.id
          : item.name !== ds.name
      )

    ].slice(0, 5))

    if (ds.id && !countedIds.current.has(ds.id)) {

      countedIds.current.add(ds.id)

      writeStorage(
        'dp_counted_ids',
        [...countedIds.current]
      )

      setStats(previous => ({
        datasets: previous.datasets + 1,
        rows: previous.rows + ds.profile.rows
      }))

      refreshDatasets().catch(() => {})

    }

  }


  // ==========================================================================
  // OPEN STORED DATASET
  // ==========================================================================

  async function openDataset(id) {

    const version = ++selectionVersion.current

    try {

      const ds = await getDataset(id)

      if (version !== selectionVersion.current) {
        return null
      }

      countedIds.current.add(id)

      writeStorage(
        'dp_counted_ids',
        [...countedIds.current]
      )

      setDataset(ds)
      setStorageError(null)

      return ds

    } catch (error) {

      setStorageError(error.message)

      throw error

    }

  }


  // ==========================================================================
  // DELETE STORED DATASET
  // ==========================================================================

  async function removeDataset(id) {

    try {

      await deleteDataset(id)

      selectionVersion.current += 1

      setDs(current =>
        current?.id === id ? null : current
      )

      if (readStorage('dp_active_dataset', null) === id) {
        writeStorage('dp_active_dataset', null)
      }

      setRecents(previous =>
        previous.filter(item => item.id !== id)
      )

      setSavedDatasets(previous =>
        previous.filter(item => item.id !== id)
      )

      setStorageError(null)

      return true

    } catch (error) {

      setStorageError(error.message)

      throw error

    }

  }


  // ==========================================================================
  // RESTORE DATASET ON PAGE REFRESH
  // ==========================================================================

  useEffect(() => {

    let cancelled = false

    const version = selectionVersion.current

    async function initialize() {

      const activeId = readStorage(
        'dp_active_dataset',
        null
      )

      try {

        const datasets = await listDatasets()

        if (!cancelled) {
          setSavedDatasets(datasets)
        }

        if (activeId && !cancelled) {

          const ds = await getDataset(activeId)

          if (
            !cancelled &&
            version === selectionVersion.current
          ) {

            countedIds.current.add(activeId)

            writeStorage(
              'dp_counted_ids',
              [...countedIds.current]
            )

            setDs(ds)

          }

        }

      } catch (error) {

        if (!cancelled) {

          setStorageError(error.message)

          if (
            error.status === 404 &&
            version === selectionVersion.current
          ) {
            writeStorage('dp_active_dataset', null)
          }

        }

      } finally {

        if (!cancelled) {
          setRestoring(false)
        }

      }

    }

    initialize()

    return () => {
      cancelled = true
    }

  }, [])


  // ==========================================================================
  // PERSIST RECENTS AND STATISTICS
  // ==========================================================================

  useEffect(() => {
    writeStorage('dp_recents', recents)
  }, [recents])


  useEffect(() => {
    writeStorage('dp_stats', stats)
  }, [stats])


  // ==========================================================================
  // EXPOSE GLOBAL STATE
  // ==========================================================================

  return (

    <Ctx.Provider
      value={{
        dataset,
        setDataset,
        recents,
        stats,
        savedDatasets,
        restoring,
        storageError,
        refreshDatasets,
        openDataset,
        removeDataset
      }}
    >

      {children}

    </Ctx.Provider>

  )

}
