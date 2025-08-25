import React, { useState } from 'react'
import { useAuth } from '../hooks/useAuth'

function TopNavigation() {
  const { user, logout } = useAuth()
  const [dropdownOpen, setDropdownOpen] = useState(false)

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 bg-gray-800 border-b border-gray-700 px-6 py-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-8">
          <div className="flex items-center space-x-2">
            <div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
              <i className="fas fa-bolt text-white text-sm"></i>
            </div>
            <span className="text-xl font-bold text-white">Blink.AI</span>
          </div>
          <div className="hidden md:flex items-center space-x-6">
            <a href="#" className="text-gray-300 hover:text-white transition-colors">Platform</a>
            <a href="#" className="text-gray-300 hover:text-white transition-colors">Solutions</a>
            <a href="#" className="text-gray-300 hover:text-white transition-colors">Pricing</a>
            <a href="#" className="text-gray-300 hover:text-white transition-colors">Resources</a>
          </div>
        </div>
        <div className="flex items-center space-x-4">
          <div className="relative">
            <button
              onClick={() => setDropdownOpen(!dropdownOpen)}
              className="flex items-center space-x-2 text-gray-300 hover:text-white transition-colors"
            >
              <div className="w-8 h-8 bg-gray-600 rounded-full flex items-center justify-center">
                <i className="fas fa-user text-sm"></i>
              </div>
              <span className="hidden md:inline">{user?.email || 'user@example.com'}</span>
              <i className="fas fa-chevron-down text-xs"></i>
            </button>
            
            {dropdownOpen && (
              <div className="absolute right-0 mt-2 w-48 bg-gray-800 rounded-lg shadow-lg border border-gray-700">
                <div className="py-2">
                  <a href="#" className="block px-4 py-2 text-gray-300 hover:text-white hover:bg-gray-700">
                    Profile
                  </a>
                  <a href="#" className="block px-4 py-2 text-gray-300 hover:text-white hover:bg-gray-700">
                    Account Settings
                  </a>
                  <div className="border-t border-gray-700 my-2"></div>
                  <button
                    onClick={logout}
                    className="block w-full text-left px-4 py-2 text-gray-300 hover:text-white hover:bg-gray-700"
                  >
                    Sign Out
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </nav>
  )
}

export default TopNavigation