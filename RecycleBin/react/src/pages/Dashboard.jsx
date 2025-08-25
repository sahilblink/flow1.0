import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'

function Dashboard() {
  const [dashboardData, setDashboardData] = useState({
    user_name: 'Test1',
    phone_number: null,
    total_calls: '1,234',
    active_flows: '23',
    success_rate: '98.5%',
    phone_count: '0',
    waba_info: null
  })

  useEffect(() => {
    // Fetch dashboard data from backend
    fetchDashboardData()
  }, [])

  async function fetchDashboardData() {
    try {
      const response = await fetch('/api/dashboard/data')
      if (response.ok) {
        const data = await response.json()
        setDashboardData(prev => ({ ...prev, ...data }))
      }
    } catch (error) {
      console.error('Failed to fetch dashboard data:', error)
    }
  }

  return (
    <div className="animate-fade-in">
      {/* Welcome Section */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-white mb-2">
          Welcome back, {dashboardData.user_name}! 👋
        </h1>
        <div className="flex items-center space-x-4 text-gray-400">
          {dashboardData.phone_number ? (
            <span><i className="fas fa-phone mr-2"></i>{dashboardData.phone_number}</span>
          ) : (
            <span><i className="fas fa-phone mr-2"></i>No phone number registered</span>
          )}
          <span><i className="fas fa-clock mr-2"></i>Last updated: Just now</span>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <div className="kpi-card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-400 text-sm mb-1">Total Calls</p>
              <p className="text-2xl font-bold text-white">{dashboardData.total_calls}</p>
            </div>
            <div className="w-12 h-12 bg-blue-500/20 rounded-lg flex items-center justify-center">
              <i className="fas fa-phone-alt text-blue-400"></i>
            </div>
          </div>
          <div className="mt-4 flex items-center text-green-400 text-sm">
            <i className="fas fa-arrow-up mr-1"></i>
            <span>12% from last month</span>
          </div>
        </div>

        <div className="kpi-card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-400 text-sm mb-1">Active Flows</p>
              <p className="text-2xl font-bold text-white">{dashboardData.active_flows}</p>
            </div>
            <div className="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center">
              <i className="fas fa-project-diagram text-green-400"></i>
            </div>
          </div>
          <div className="mt-4 flex items-center text-green-400 text-sm">
            <i className="fas fa-arrow-up mr-1"></i>
            <span>8% from last month</span>
          </div>
        </div>

        <div className="kpi-card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-400 text-sm mb-1">Success Rate</p>
              <p className="text-2xl font-bold text-white">{dashboardData.success_rate}</p>
            </div>
            <div className="w-12 h-12 bg-purple-500/20 rounded-lg flex items-center justify-center">
              <i className="fas fa-chart-line text-purple-400"></i>
            </div>
          </div>
          <div className="mt-4 flex items-center text-green-400 text-sm">
            <i className="fas fa-arrow-up mr-1"></i>
            <span>2.1% from last month</span>
          </div>
        </div>

        <div className="kpi-card">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-gray-400 text-sm mb-1">Phone Numbers</p>
              <p className="text-2xl font-bold text-white">{dashboardData.phone_count}</p>
            </div>
            <div className="w-12 h-12 bg-orange-500/20 rounded-lg flex items-center justify-center">
              <i className="fas fa-hashtag text-orange-400"></i>
            </div>
          </div>
          <div className="mt-4 flex items-center text-gray-400 text-sm">
            <i className="fas fa-minus mr-1"></i>
            <span>No change</span>
          </div>
        </div>
      </div>

      {/* Feature Cards */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Create Flow Card */}
        <div className="feature-card">
          <div className="mb-4">
            <div className="w-12 h-12 bg-blue-500/20 rounded-lg flex items-center justify-center mb-4">
              <i className="fas fa-plus text-blue-400 text-xl"></i>
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Create Flow</h3>
            <p className="text-gray-400 mb-6">Design and deploy automated conversation flows for your WhatsApp Business.</p>
          </div>
          <div className="space-y-3">
            <button className="w-full btn-primary">
              <i className="fas fa-plus mr-2"></i>Create Flow
            </button>
            <Link to="/my-pathway" className="w-full btn-secondary inline-block text-center">
              <i className="fas fa-magic mr-2"></i>Generate with AI
            </Link>
          </div>
        </div>

        {/* Phone Numbers Card */}
        <div className="feature-card">
          <div className="mb-4">
            <div className="w-12 h-12 bg-green-500/20 rounded-lg flex items-center justify-center mb-4">
              <i className="fas fa-phone text-green-400 text-xl"></i>
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Phone Numbers</h3>
            <p className="text-gray-400 mb-6">Manage your WhatsApp Business phone numbers and register new ones.</p>
          </div>
          <div className="space-y-3">
            <Link to="/whatsapp-details" className="w-full btn-primary inline-block text-center">
              <i className="fas fa-eye mr-2"></i>View Numbers
            </Link>
          </div>
        </div>

        {/* Analytics Card */}
        <div className="feature-card">
          <div className="mb-4">
            <div className="w-12 h-12 bg-purple-500/20 rounded-lg flex items-center justify-center mb-4">
              <i className="fas fa-chart-bar text-purple-400 text-xl"></i>
            </div>
            <h3 className="text-xl font-bold text-white mb-2">Analytics</h3>
            <p className="text-gray-400 mb-6">Track performance metrics and view detailed call history reports.</p>
          </div>
          <div className="space-y-3">
            <button className="w-full btn-primary">
              <i className="fas fa-chart-line mr-2"></i>View Analytics
            </button>
            <Link to="/chat-history" className="w-full btn-secondary inline-block text-center">
              <i className="fas fa-history mr-2"></i>Call History
            </Link>
          </div>
        </div>
      </div>

      {/* WABA Information */}
      {dashboardData.waba_info && (
        <div className="mt-8">
          <div className="card">
            <h3 className="text-xl font-bold text-white mb-4">
              <i className="fab fa-whatsapp text-green-400 mr-2"></i>
              Connected WhatsApp Business Account
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <p className="text-gray-400 text-sm">Account Name</p>
                <p className="text-white font-medium">{dashboardData.waba_info.name}</p>
              </div>
              <div>
                <p className="text-gray-400 text-sm">WABA ID</p>
                <p className="text-white font-medium">{dashboardData.waba_info.id}</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Dashboard