import { useCallback, useEffect, useMemo, useState } from 'react'
import PropTypes from 'prop-types'
import { fetchMenuCatalog } from '../services/menuCatalog.js'
import { MenuCatalogContext } from './menuCatalogContext.js'

export function MenuCatalogProvider({ children }) {
  const [catalog, setCatalog] = useState({ categories: [], items: [] })
  const [status, setStatus] = useState('loading')
  const [error, setError] = useState('')
  const [requestNumber, setRequestNumber] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    setStatus('loading')
    setError('')

    fetchMenuCatalog({ signal: controller.signal })
      .then(setCatalog)
      .then(() => setStatus('success'))
      .catch((requestError) => {
        if (controller.signal.aborted) {
          return
        }
        setError(
          requestError instanceof Error
            ? requestError.message
            : 'Could not load the menu. Please try again.',
        )
        setStatus('error')
      })

    return () => controller.abort()
  }, [requestNumber])

  const retry = useCallback(() => {
    setStatus('loading')
    setRequestNumber((current) => current + 1)
  }, [])

  const value = useMemo(() => ({
    ...catalog,
    status,
    error,
    retry,
  }), [catalog, status, error, retry])

  return (
    <MenuCatalogContext.Provider value={value}>
      {children}
    </MenuCatalogContext.Provider>
  )
}

MenuCatalogProvider.propTypes = {
  children: PropTypes.node.isRequired,
}

