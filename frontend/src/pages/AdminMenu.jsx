import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/useAuth.js'
import {
  createAdminMenuItem,
  deleteAdminMenuItem,
  fetchAdminCategories,
  fetchAdminMenuItems,
  updateAdminMenuItem,
} from '../services/adminMenu.js'
import '../styles/admin-menu.css'

const EMPTY_FORM = {
  category_id: '',
  name: '',
  description: '',
  price: '',
  image_url: '',
  is_available: true,
  preparation_time: '',
  ingredient_ids: [],
  allergen_ids: [],
}

function AdminMenu() {
  const { accessToken } = useAuth()
  const [items, setItems] = useState([])
  const [categories, setCategories] = useState([])
  const [status, setStatus] = useState('loading')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [form, setForm] = useState(EMPTY_FORM)
  const [editingId, setEditingId] = useState(null)
  const [saving, setSaving] = useState(false)

  const loadCatalog = useCallback(async (signal) => {
    setStatus('loading')
    setError('')
    try {
      const [loadedItems, loadedCategories] = await Promise.all([
        fetchAdminMenuItems({ token: accessToken, signal }),
        fetchAdminCategories({ token: accessToken, signal }),
      ])
      if (!Array.isArray(loadedItems) || !Array.isArray(loadedCategories)) {
        throw new Error('The API returned an invalid catalog response.')
      }
      setItems(loadedItems)
      setCategories(loadedCategories)
      setStatus('success')
    } catch (requestError) {
      if (!signal?.aborted) {
        setError(requestError instanceof Error ? requestError.message : 'Could not load menu data.')
        setStatus('error')
      }
    }
  }, [accessToken])

  useEffect(() => {
    if (!accessToken) {
      return undefined
    }
    const controller = new AbortController()
    loadCatalog(controller.signal)
    return () => controller.abort()
  }, [accessToken, loadCatalog])

  function startCreate() {
    setEditingId(null)
    setForm({
      ...EMPTY_FORM,
      category_id: categories[0]?.id ? String(categories[0].id) : '',
    })
    setError('')
    setSuccess('')
  }

  function startEdit(item) {
    setEditingId(item.id)
    setForm({
      category_id: String(item.category_id),
      name: item.name || '',
      description: item.description || '',
      price: String(item.price),
      image_url: item.image_url || '',
      is_available: item.is_available,
      preparation_time: item.preparation_time == null ? '' : String(item.preparation_time),
    })
    setError('')
    setSuccess('')
  }

  function updateForm(field, value) {
    setForm((current) => ({ ...current, [field]: value }))
  }

  function validateForm() {
    if (!form.category_id || !form.name.trim()) {
      return 'Category and name are required.'
    }
    const price = Number(form.price)
    if (!Number.isFinite(price) || price <= 0) {
      return 'Price must be greater than zero.'
    }
    if (
      form.preparation_time !== ''
      && (!Number.isSafeInteger(Number(form.preparation_time))
        || Number(form.preparation_time) <= 0)
    ) {
      return 'Preparation time must be a positive integer.'
    }
    return ''
  }

  async function handleSubmit(event) {
    event.preventDefault()
    const validationError = validateForm()
    if (validationError) {
      setError(validationError)
      return
    }

    setSaving(true)
    setError('')
    setSuccess('')
    const payload = {
      category_id: Number(form.category_id),
      name: form.name.trim(),
      description: form.description.trim() || null,
      price: form.price,
      image_url: form.image_url.trim() || null,
      is_available: form.is_available,
      preparation_time: form.preparation_time === ''
        ? null
        : Number(form.preparation_time),
    }

    try {
      if (editingId) {
        await updateAdminMenuItem(editingId, payload, { token: accessToken })
        setSuccess('Menu item updated.')
      } else {
        await createAdminMenuItem({
          ...payload,
          ingredient_ids: [],
          allergen_ids: [],
        }, { token: accessToken })
        setSuccess('Menu item added.')
      }
      setEditingId(null)
      setForm(EMPTY_FORM)
      await loadCatalog()
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Could not save menu item.')
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(item) {
    if (!window.confirm(`Delete "${item.name}"?`)) {
      return
    }
    setError('')
    setSuccess('')
    try {
      await deleteAdminMenuItem(item.id, { token: accessToken })
      setSuccess('Menu item deleted.')
      await loadCatalog()
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : 'Could not delete menu item.')
    }
  }

  return (
    <section className="admin-menu-page" aria-labelledby="admin-menu-title">
      <header className="admin-menu-header">
        <div>
          <p className="eyebrow">Administration</p>
          <h1 id="admin-menu-title">Menu Management</h1>
        </div>
        <Link className="button button-secondary" to="/admin">Back to dashboard</Link>
      </header>

      {error && <p className="admin-menu-error" role="alert">{error}</p>}
      {success && <p className="admin-menu-success" role="status">{success}</p>}

      {status === 'loading' && <p role="status">Loading menu data...</p>}

      {status === 'success' && (
        <>
          <div className="admin-menu-actions">
            <button type="button" className="button button-primary" onClick={startCreate}>
              Add item
            </button>
          </div>

          <form className="admin-menu-form" onSubmit={handleSubmit}>
            <h2>{editingId ? 'Edit item' : 'Add item'}</h2>
            <label>
              Category
              <select value={form.category_id} onChange={(event) => updateForm('category_id', event.target.value)} required>
                <option value="">Select category</option>
                {categories.map((category) => (
                  <option value={category.id} key={category.id}>{category.name}</option>
                ))}
              </select>
            </label>
            <label>
              Name
              <input value={form.name} onChange={(event) => updateForm('name', event.target.value)} maxLength={150} required />
            </label>
            <label>
              Description
              <textarea value={form.description} onChange={(event) => updateForm('description', event.target.value)} />
            </label>
            <label>
              Price
              <input type="number" min="0.01" step="0.01" value={form.price} onChange={(event) => updateForm('price', event.target.value)} required />
            </label>
            <label>
              Image URL
              <input type="url" value={form.image_url} onChange={(event) => updateForm('image_url', event.target.value)} />
            </label>
            <label>
              Preparation time
              <input type="number" min="1" step="1" value={form.preparation_time} onChange={(event) => updateForm('preparation_time', event.target.value)} />
            </label>
            <label className="admin-menu-available">
              <input type="checkbox" checked={form.is_available} onChange={(event) => updateForm('is_available', event.target.checked)} />
              Available
            </label>
            <div className="admin-menu-form-actions">
              <button type="submit" className="button button-primary" disabled={saving}>
                {saving ? 'Saving...' : editingId ? 'Save changes' : 'Add item'}
              </button>
              {editingId && (
                <button type="button" className="button button-secondary" onClick={() => { setEditingId(null); setForm(EMPTY_FORM) }}>
                  Cancel
                </button>
              )}
            </div>
          </form>

          {items.length === 0 ? (
            <section className="admin-menu-empty">
              <h2>No menu items</h2>
              <p>Add a menu item to populate the catalog.</p>
            </section>
          ) : (
            <div className="admin-menu-table-wrap">
              <table className="admin-menu-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Category</th>
                    <th>Price</th>
                    <th>Available</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((item) => (
                    <tr key={item.id}>
                      <td>{item.name}</td>
                      <td>{categories.find((category) => category.id === item.category_id)?.name || item.category_id}</td>
                      <td>{item.price}</td>
                      <td>{item.is_available ? 'Yes' : 'No'}</td>
                      <td>
                        <button type="button" onClick={() => startEdit(item)}>Edit</button>
                        <button type="button" onClick={() => handleDelete(item)}>Delete</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  )
}

export default AdminMenu
