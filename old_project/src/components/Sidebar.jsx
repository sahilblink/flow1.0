import React from 'react'

function Sidebar({ currentPath }) {
  const menuItems = [
    // Core Features
    { path: '/dashboard', icon: 'fas fa-tachometer-alt', label: 'Dashboard' },

    // Flow Management
    { path: '/flow-builder', icon: 'fas fa-project-diagram', label: 'Flow Builder' },
    { path: '/ai-generator', icon: 'fas fa-magic', label: 'AI Generator' },
    { path: '/test-pathway', icon: 'fas fa-route', label: 'Test Pathway' },
    { path: '/my-pathway', icon: 'fas fa-user-check', label: 'My Pathway' },

    // Analytics & Monitoring
    { path: '/analytics', icon: 'fas fa-chart-bar', label: 'Analytics' },
    { path: '/chat-history', icon: 'fas fa-comments', label: 'Chat History' },

    // Development & Testing
    { path: '/api-check', icon: 'fas fa-flask', label: 'API Testing' },

    // Account Management
    { path: '/bm-accounts', icon: 'fas fa-building', label: 'BM Accounts' },
    { path: '/whatsapp-details', icon: 'fab fa-whatsapp', label: 'WhatsApp Account Details' },
    { path: '/manage-phones', icon: 'fas fa-phone-alt', label: 'Manage Phone Numbers' },

    // Configuration
    { path: '/settings', icon: 'fas fa-cog', label: 'Settings' }
  ]

  const handleNavigation = (path) => {
    // Redirect to Flask templates instead of React routes
    window.location.href = path
  }

  return (
    <aside className="w-64 bg-gray-800 border-r border-gray-700 flex flex-col">
      <div className="flex-1 px-4 py-6">
        <nav className="space-y-2">
          {menuItems.map((item) => (
            <a
              key={item.path}
              href={item.path}
              className={
                window.location.pathname === item.path
                  ? 'sidebar-link-active'
                  : 'sidebar-link'
              }
              onClick={(e) => {
                e.preventDefault() // Prevent default anchor behavior
                handleNavigation(item.path)
              }}
            >
              <i className={`${item.icon} w-5`}></i>
              <span>{item.label}</span>
            </a>
          ))}
        </nav>
      </div>
    </aside>
  )
}

export default Sidebar