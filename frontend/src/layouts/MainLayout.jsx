import React from 'react'
import Sidebar from '../components/Sidebar.jsx'

export default function MainLayout({ children }) {
  return (
    <div className="app">
      <Sidebar />
      <main className="main-content">{children}</main>
    </div>
  )
}
