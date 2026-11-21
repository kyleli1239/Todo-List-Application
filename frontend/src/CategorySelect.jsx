import React from 'react'

export default function CategorySelect({ id, value, options, onChange, disabled = false }) {
  return (
    <select
      id={id}
      className="category-select"
      value={value ?? ''}
      onChange={e => onChange(Number(e.target.value))}
      disabled={disabled}
      aria-label="Task category"
    >
      {value == null && <option value="" disabled>Select category</option>}
      {options.map(option => (
        <option key={option.id} value={option.id}>{option.name}</option>
      ))}
    </select>
  )
}