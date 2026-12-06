import React from 'react'
import { NavLink } from 'react-router-dom'

const NAV_ITEMS = [
  { to: '/', label: 'Home', icon: '🏠' },
  { to: '/vault', label: 'Knowledge Vault', icon: '📁' },
  { to: '/chat', label: 'Chat with Echo', icon: '💬' },
  { to: '/graph', label: 'Knowledge Graph', icon: '🧠' },
  { to: '/decisions', label: 'Decision Timeline', icon: '📅' },
  { to: '/decision-memory', label: 'Decision Memory', icon: '🏛️' },
  { to: '/compatibility', label: 'Compatibility Intelligence', icon: '🧩' },
  { to: '/intelligence', label: 'Intelligence Center', icon: '⚡' },
  { to: '/settings', label: 'Settings', icon: '⚙️' },
]

export default function Sidebar() {
  return (
    <aside className="sidebar">
      <div className="logo">
        <div className="logo-icon">🤖</div>
        <h2>ECHO</h2>
        <p>ENGINEERING MEMORY</p>
      </div>

      <div className="section-title">WORKSPACE</div>
      <nav>
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              isActive ? 'nav-link active' : 'nav-link'
            }
          >
            <span>{item.icon}</span>
            <span>{item.label}</span>
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
