import React from 'react'
import { useLocation } from 'react-router-dom'
import Sidebar from './Sidebar'
import TopNavigation from './TopNavigation'

function Layout({ children }) {
  const location = useLocation()

  return (
    <div className="min-h-screen bg-gray-900">
      <TopNavigation />
      <div className="flex h-screen pt-16">
        <Sidebar currentPath={location.pathname} />
        <main className="flex-1 overflow-auto">
          <div className="p-6">
            {children}
          </div>
        </main>
      </div>
    </div>
  )
}

export default Layout