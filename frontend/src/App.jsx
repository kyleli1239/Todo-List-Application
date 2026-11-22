import React, { useEffect, useState } from 'react'
import StatusSelect from './StatusSelect'
import PrioritySelect from './PrioritySelect'
import CategorySelect from './CategorySelect'

const API = 'http://localhost:5000/api/items'
const CATEGORIES_API = 'http://localhost:5000/api/categories'
const STATUSES = ['Not Started', 'In Progress', 'Completed', 'Blocked']
const PRIORITIES = ['Low', 'Medium', 'High', 'Critical']
const MAX_TASK_NAME_LENGTH = 30
const MAX_CATEGORY_NAME_LENGTH = 30
const MAX_CUSTOM_CATEGORIES = 8

async function parseResponse(response) {
  const data = response.status === 204 ? null : await response.json()
  if (!response.ok) {
    throw new Error(data?.error || `Request failed (${response.status})`)
  }
  return data
}

export default function App() {
  const [items, setItems] = useState([])
  const [name, setName] = useState('')
  const [categories, setCategories] = useState([])
  const [categoryId, setCategoryId] = useState(null)
  const [newCategoryName, setNewCategoryName] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [updatingStatusId, setUpdatingStatusId] = useState(null)
  const [updatingPriorityId, setUpdatingPriorityId] = useState(null)
  const [updatingCategoryId, setUpdatingCategoryId] = useState(null)
  const defaultCategoryId = categories.find(c => c.name === 'Other')?.id ?? null // Default category is Other
  const customCategoryCount = categories.filter(category => !category.is_default).length
  const customCategoryLimitReached = customCategoryCount >= MAX_CUSTOM_CATEGORIES

  useEffect(() => { loadItems(); loadCategories() }, [])

  async function loadItems() {
    setLoading(true)
    setError('')

    try {
      const response = await fetch(API)
      const data = await parseResponse(response)
      setItems(data.map(item => ({
        ...item,
        status: item.status || 'Not Started',
        priority: item.priority || 'Medium'
      })))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function loadCategories() {
    try {
      const response = await fetch(CATEGORIES_API)
      setCategories(await parseResponse(response))
    } catch (err) {
      setError(err.message)
    }
  }

  async function addCategory(e) {
    e.preventDefault()
    if (!newCategoryName.trim()) {
      setError('Category name is required.')
      return
    }
    if (newCategoryName.trim().length > MAX_CATEGORY_NAME_LENGTH) {
      setError(`Category name must be ${MAX_CATEGORY_NAME_LENGTH} characters or fewer.`)
      return
    }
    if (customCategoryLimitReached) {
      setError(`You can create a maximum of ${MAX_CUSTOM_CATEGORIES} custom categories.`)
      return
    }
    setError('')
    try {
      const response = await fetch(CATEGORIES_API, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: newCategoryName.trim() })
      })
      const created = await parseResponse(response)
      setNewCategoryName('')
      await loadCategories()
      setCategoryId(created.id)
    } catch (err) {
      setError(err.message)
    }
  }

  async function deleteCategory(id) {
    setError('')
    try {
      const response = await fetch(`${CATEGORIES_API}/${id}`, { method: 'DELETE' })
      await parseResponse(response)
      if (categoryId === id) setCategoryId(null)
      await loadCategories()
      await loadItems()
    } catch (err) {
      setError(err.message)
    }
  }

  async function addItem(e) {
    e.preventDefault()
    if (!name.trim()) {
      setError('Task name is required.')
      return
    }
    if (name.trim().length > MAX_TASK_NAME_LENGTH) {
      setError(`Task name must be ${MAX_TASK_NAME_LENGTH} characters or fewer.`)
      return
    }
    setError('')
    try {
      const response = await fetch(API, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: name.trim(), category_id: categoryId ?? defaultCategoryId })
      })
      await parseResponse(response)
      setName('')
      setCategoryId(null)
      await loadItems()
    } catch (err) {
      setError(err.message)
    }
  }

  async function deleteItem(id) {
    setError('')
    try {
      const response = await fetch(`${API}/${id}`, { method: 'DELETE' })
      await parseResponse(response)
      await loadItems()
    } catch (err) {
      setError(err.message)
    }
  }

  async function changeStatus(id, status) {
    setError('')
    setUpdatingStatusId(id)
    try {
      const response = await fetch(`${API}/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status })
      })
      const updatedItem = await parseResponse(response)
      setItems(currentItems => currentItems.map(item =>
        item.id === id ? updatedItem : item
      ))
    } catch (err) {
      setError(err.message)
    } finally {
      setUpdatingStatusId(null)
    }
  }

  async function changePriority(id, priority) {
    setError('')
    setUpdatingPriorityId(id)
    try {
      const response = await fetch(`${API}/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ priority })
      })
      const updatedItem = await parseResponse(response)
      setItems(currentItems => currentItems.map(item =>
        item.id === id ? updatedItem : item
      ))
    } catch (err) {
      setError(err.message)
    } finally {
      setUpdatingPriorityId(null)
    }
  }

  async function changeCategory(id, newCategoryId) {
    setError('')
    setUpdatingCategoryId(id)
    try {
      const response = await fetch(`${API}/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ category_id: newCategoryId })
      })
      const updatedItem = await parseResponse(response)
      setItems(currentItems => currentItems.map(item =>
        item.id === id ? updatedItem : item
      ))
    } catch (err) {
      setError(err.message)
    } finally {
      setUpdatingCategoryId(null)
    }
  }

  return (
    <div className="container">
      <header className="page-header">
        <div>
          <p className="eyebrow">TASK TRACKER</p>
          <h1>Tasks</h1>
        </div>
        <span className="task-count">{items.length} {items.length === 1 ? 'task' : 'tasks'}</span>
      </header>

      {error && <p className="error-message" role="alert">{error}</p>}

      <form className="add-form" onSubmit={addItem}>
        <label className="visually-hidden" htmlFor="new-task">New task name</label>
        <input
          id="new-task"
          value={name}
          onChange={e => setName(e.target.value)}
          placeholder="What needs to be done?"
          maxLength={MAX_TASK_NAME_LENGTH}
          required
        />
        <label className="visually-hidden" htmlFor="new-task-category">Task category</label>
        <CategorySelect
          id="new-task-category"
          value={categoryId ?? defaultCategoryId}
          options={categories}
          onChange={setCategoryId}
          disabled={loading}
        />
        <span className="character-count" aria-live="polite">
          {name.length}/{MAX_TASK_NAME_LENGTH}
        </span>
        <button className="button button-primary" type="submit" disabled={loading || !name.trim()}>
          Add task
        </button>
      </form>

      <section className="category-panel" aria-labelledby="category-heading">
        <h2 id="category-heading">Categories</h2>
        <ul className="category-list">
          {categories.map(c => (
            <li key={c.id} className={c.is_default ? 'category-chip' : 'category-chip category-chip-custom'}>
              <span>{c.name}</span>
              {!c.is_default && (
                <button
                  className="chip-delete"
                  type="button"
                  aria-label={`Delete category ${c.name}`}
                  onClick={() => deleteCategory(c.id)}
                  disabled={loading}
                >
                  ×
                </button>
              )}
            </li>
          ))}
        </ul>
        <form className="category-form" onSubmit={addCategory}>
          <label className="visually-hidden" htmlFor="new-category">New category name</label>
          <input
            id="new-category"
            value={newCategoryName}
            onChange={e => setNewCategoryName(e.target.value)}
            placeholder="Create a new category"
            maxLength={MAX_CATEGORY_NAME_LENGTH}
            required
          />
          <span className="character-count" aria-live="polite">
            {newCategoryName.length}/{MAX_CATEGORY_NAME_LENGTH}
          </span>
          <button
            className="button button-secondary"
            type="submit"
            disabled={loading || !newCategoryName.trim() || customCategoryLimitReached}
          >
            Add category
          </button>
        </form>
        <p className="category-hint">
          {customCategoryCount} of {MAX_CUSTOM_CATEGORIES} custom categories used.
          Deleting a custom category moves its tasks to Other. Default categories cannot be deleted.
        </p>
      </section>

      {loading && <p className="loading-message" role="status">Loading tasks...</p>}

      <div className="table-wrapper">
        <table className="task-table">
          <thead>
            <tr>
              <th scope="col">Task</th>
              <th scope="col">Description</th>
              <th scope="col">Status</th>
              <th scope="col">Priority</th>
              <th scope="col">Category</th>
              <th scope="col"><span className="visually-hidden">Actions</span></th>
            </tr>
          </thead>
          <tbody>
            {items.length === 0 ? (
              <tr>
                <td className="empty-state" colSpan="6">
                  {loading ? 'Loading tasks...' : 'No tasks yet. Add one above to get started.'}
                </td>
              </tr>
            ) : items.map(it => (
              <tr key={it.id}>
                <td className="task-name">{it.name}</td>
                <td className="task-description">{it.description || '—'}</td>
                <td>
                  <StatusSelect
                    id={`status-${it.id}`}
                    value={it.status}
                    options={STATUSES}
                    onChange={status => changeStatus(it.id, status)}
                    disabled={loading || updatingStatusId === it.id}
                  />
                </td>
                <td>
                  <PrioritySelect
                    id={`priority-${it.id}`}
                    value={it.priority}
                    options={PRIORITIES}
                    onChange={priority => changePriority(it.id, priority)}
                    disabled={loading || updatingPriorityId === it.id}
                  />
                </td>
                <td>
                  <CategorySelect
                    id={`category-${it.id}`}
                    value={it.category_id}
                    options={categories}
                    onChange={newId => changeCategory(it.id, newId)}
                    disabled={loading || updatingCategoryId === it.id}
                  />
                </td>
                <td className="actions-cell">
                  <button
                    className="button button-danger"
                    type="button"
                    onClick={() => deleteItem(it.id)}
                    disabled={loading}
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}