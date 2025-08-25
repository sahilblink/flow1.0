import { useState, useEffect } from 'react'

export function useAuth() {
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [loading, setLoading] = useState(true)
  const [user, setUser] = useState(null)

  useEffect(() => {
    // Check for authentication state on app load
    checkAuthStatus()
  }, [])

  async function checkAuthStatus() {
    try {
      // First check localStorage for immediate feedback
      const storedToken = localStorage.getItem('user_token')
      const storedEmail = localStorage.getItem('user_email')
      const storedStatus = localStorage.getItem('user_status')
      const userAuthenticated = localStorage.getItem('user_authenticated')

      if (storedToken || userAuthenticated === 'true') {
        setIsAuthenticated(true)
        setUser({
          email: storedEmail || 'user@example.com',
          status: storedStatus || 'active',
          token: storedToken
        })
        setLoading(false)
        return
      }

      // Fallback to server check
      const response = await fetch('/api/get-token')
      if (response.ok) {
        const data = await response.json()
        if (data.success && data.token) {
          // Store in localStorage for future use
          localStorage.setItem('user_token', data.token)
          localStorage.setItem('user_email', data.user_email || '')
          localStorage.setItem('user_status', data.user_status || 'active')
          localStorage.setItem('user_authenticated', 'true')
          
          setIsAuthenticated(true)
          setUser({
            email: data.user_email,
            status: data.user_status,
            token: data.token
          })
        } else if (data.authenticated) {
          localStorage.setItem('user_email', data.user_email || '')
          localStorage.setItem('user_status', data.user_status || 'active')
          localStorage.setItem('user_authenticated', 'true')
          
          setIsAuthenticated(true)
          setUser({
            email: data.user_email,
            status: data.user_status
          })
        } else {
          setIsAuthenticated(false)
          setUser(null)
          // Clear localStorage if not authenticated
          localStorage.removeItem('user_token')
          localStorage.removeItem('user_email')
          localStorage.removeItem('user_status')
          localStorage.removeItem('user_authenticated')
        }
      } else {
        setIsAuthenticated(false)
        setUser(null)
      }
    } catch (error) {
      console.error('Auth check failed:', error)
      setIsAuthenticated(false)
      setUser(null)
    } finally {
      setLoading(false)
    }
  }

  function connectWhatsApp() {
    // Redirect to Flask OAuth endpoint
    window.location.href = '/api/connect'
  }

  function logout() {
    // Clear localStorage
    localStorage.removeItem('user_token')
    localStorage.removeItem('user_email')
    localStorage.removeItem('user_status')
    localStorage.removeItem('user_authenticated')
    localStorage.removeItem('user_first_name')
    localStorage.removeItem('user_last_name')
    localStorage.removeItem('user_phone')
    localStorage.removeItem('login_timestamp')
    
    // Clear auth state and redirect to logout
    setIsAuthenticated(false)
    setUser(null)
    window.location.href = '/logout'
  }

  return {
    isAuthenticated,
    loading,
    user,
    connectWhatsApp,
    logout,
    checkAuthStatus
  }
}