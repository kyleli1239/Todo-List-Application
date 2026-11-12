import React, { useEffect, useState } from 'react'
import StatusSelect from './StatusSelect'

const API = 'http://localhost:5000/api/items'
const STATUSES = ['Not Started', 'In Progress', 'Completed', 'Blocked']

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
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [updatingStatusId, setUpdatingStatusId] = useState(null)

  useEffect(() => { loadItems() }, [])

  async function loadItems() {
    setLoading(true)
    setError('')

    try {
      const response = await fetch(API)
      const data = await parseResponse(response)
      setItems(data.map(item => ({
        ...item,
        status: item.status || 'Not Started'
      })))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  async function addItem(e) {
    e.preventDefault()
    if (!name.trim()) return
    await fetch(API, {method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({name})})
    setName('')
    await loadItems()
  }

  async function deleteItem(id) {
    await fetch(`${API}/${id}`, {method: 'DELETE'})
    await loadItems()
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

  return (
    <div className="container">
      <h1>Items</h1>

      {error && (
        <p className="error-message" role="alert">
          {error}
        </p>
      )}

      {loading && (
        <p className="loading-message" role="status">
          Loading tasks...
        </p>
      )}

      <form onSubmit={addItem}>
        <input
          value={name}
          onChange={e => setName(e.target.value)}
          placeholder="New item name"
        />
        <button type="submit">Add</button>
      </form>

      <ul>
        {items.map(it => (
          <li key={it.id}>
            <strong>{it.name}</strong> {it.description || ''}

            <StatusSelect
              id={`status-${it.id}`}
              value={it.status}
              options={STATUSES}
              onChange={status => changeStatus(it.id, status)}
              disabled={loading || updatingStatusId === it.id}
            />

            <button onClick={() => deleteItem(it.id)}>
              Delete
            </button>
          </li>
        ))}
      </ul>
    </div>
  )
}