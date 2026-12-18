import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/useAuth.js'
import { apiRequest } from '../services/api.js'
import '../styles/admin.css'

function AdminAccess() {
  const { accessToken } = useAuth()
  const [catalog, setCatalog] = useState({
    status: 'loading',
    items: [],
    categories: [],
    error: '',
  })

  useEffect(() => {
    if (!accessToken) {
      return undefined
    }

    const controller = new AbortController()

    async function loadCatalog() {
      setCatalog((current) => ({
        ...current,
        status: 'loading',
        error: '',
      }))

      try {
        const [items, categories] = await Promise.all([
          apiRequest('/menu-items/', {
            token: accessToken,
            signal: controller.signal,
          }),
          apiRequest('/categories/', {
            token: accessToken,
            signal: controller.signal,
          }),
        ])

        if (!Array.isArray(items) || !Array.isArray(categories)) {
          throw new Error('The API returned an invalid catalog response.')
        }

        setCatalog({
          status: 'success',
          items,
          categories,
          error: '',
        })
      } catch (error) {
        if (!controller.signal.aborted) {
          setCatalog({
            status: 'error',
            items: [],
            categories: [],
            error: error instanceof Error ? error.message : 'Could not load dashboard data.',
          })
        }
      }
    }

    loadCatalog()
    return () => controller.abort()
  }, [accessToken])

  const availableItems = catalog.items.filter((item) => item?.is_available === true).length
  const isEmpty = catalog.status === 'success'
    && catalog.items.length === 0
    && catalog.categories.length === 0

  return (
    <section className="admin-page" aria-labelledby="admin-dashboard-title">
      <header className="admin-header">
        <div>
          <p className="eyebrow">Administration</p>
          <h1 id="admin-dashboard-title">Admin Dashboard</h1>
        </div>
        <Link className="button button-secondary" to="/account">
          Back to account
        </Link>
      </header>

      {catalog.status === 'loading' && (
        <p className="admin-state" role="status">Loading dashboard data...</p>
      )}

      {catalog.status === 'error' && (
        <p className="admin-error" role="alert">{catalog.error}</p>
      )}

      {isEmpty && (
        <section className="admin-empty" role="status">
          <h2>No catalog data</h2>
          <p>The menu and category endpoints returned no records.</p>
        </section>
      )}

      {catalog.status === 'success' && (
        <>
          <section className="admin-summary" aria-label="Catalog summary">
            <article className="admin-summary-card">
              <p>Menu items</p>
              <strong>{catalog.items.length}</strong>
            </article>
            <article className="admin-summary-card">
              <p>Available items</p>
              <strong>{availableItems}</strong>
            </article>
            <article className="admin-summary-card">
              <p>Categories</p>
              <strong>{catalog.categories.length}</strong>
            </article>
          </section>

          <section className="admin-navigation" aria-label="Admin areas">
            <article id="orders-placeholder">
              <p className="eyebrow">Operations</p>
              <h2>Orders</h2>
              <p>View customer orders and update allowed statuses.</p>
              <Link className="button button-secondary" to="/admin/orders">Manage orders</Link>
            </article>
            <article id="menu-management-placeholder">
              <p className="eyebrow">Catalog</p>
              <h2>Menu Management</h2>
              <p>Add, edit, and delete catalog menu items.</p>
              <Link className="button button-secondary" to="/admin/menu">Manage menu</Link>
            </article>
          </section>

          <nav className="admin-quick-links" aria-label="Dashboard links">
            <Link to="/admin/orders">Orders</Link>
            <Link to="/admin/menu">Menu Management</Link>
          </nav>
        </>
      )}
    </section>
  )
}

export default AdminAccess
