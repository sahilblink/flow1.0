import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import HomePage from './pages/HomePage'
import Dashboard from './pages/Dashboard'
import BMAccounts from './pages/BMAccounts'
import RegisterNumber from './pages/RegisterNumber'
import MyPathway from './pages/MyPathway'
import ChatHistory from './pages/ChatHistory'
import WhatsAppDetails from './pages/WhatsAppDetails'
import Settings from './pages/Settings'
import { useAuth } from './hooks/useAuth'



function App() {
  const { isAuthenticated, loading } = useAuth()

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <div className="w-8 h-8 border-4 border-primary-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-400">Loading...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-gray-900">
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route
          path="/dashboard"
          element={
            isAuthenticated ? (
              <Layout>
                <Dashboard />
              </Layout>
            ) : (
              <Navigate to="/" replace />
            )
          }
        />
        <Route
          path="/bm-accounts"
          element={
            isAuthenticated ? (
              <Layout>
                <BMAccounts />
              </Layout>
            ) : (
              <Navigate to="/" replace />
            )
          }
        />
        
        <Route
          path="/my-pathway"
          element={
            isAuthenticated ? (
              <Layout>
                <MyPathway />
              </Layout>
            ) : (
              <Navigate to="/" replace />
            )
          }
        />
        <Route
          path="/chat-history"
          element={
            isAuthenticated ? (
              <Layout>
                <ChatHistory />
              </Layout>
            ) : (
              <Navigate to="/" replace />
            )
          }
        />
        <Route
          path="/whatsapp-details"
          element={
            isAuthenticated ? (
              <Layout>
                <WhatsAppDetails />
              </Layout>
            ) : (
              <Navigate to="/" replace />
            )
          }
        />
        <Route
          path="/settings"
          element={
            isAuthenticated ? (
              <Layout>
                <Settings />
              </Layout>
            ) : (
              <Navigate to="/" replace />
            )
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  )
}

export default App