import React from 'react'

export default function PrioritySelect({
  id,
  value,
  options,
  onChange,
  disabled = false,
}) {
  return (
    <select
      id={id}
      value={value}
      onChange={(event) => onChange(event.target.value)}
      disabled={disabled}
      aria-label="Task priority"
      className="priority-select"
    >
      {options.map((priority) => (
        <option key={priority} value={priority}>
          {priority}
        </option>
      ))}
    </select>
  )
}