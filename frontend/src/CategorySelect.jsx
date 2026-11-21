import React from 'react'

export default function CategorySelect({ id, value, options, onChange, disabled = false }) {
  return (
    <select
      id={id}
      className="category-select"
      value={value}
      onChange={e => onChange(e.target.value)}
      disabled={disabled}
      aria-label="Task category"
    >
      {options.map(option => (
        <option key={option} value={option}>{option}</option>
      ))}
    </select>
  )
}