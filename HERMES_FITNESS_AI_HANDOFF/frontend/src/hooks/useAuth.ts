import { useState, useEffect } from 'react'
import { apiClient } from '../api/client'
import { User } from '../types/domain'

interface TelegramWebApp {
  initData: string
  user?: {
    id: number
    first_name: string
    last_name?: string
    username?: string
    language_code?: string
    is_premium?: boolean
  }
  ready: () => void
  expand: () => void
  close: () => void
}

declare global {
  interface Window {
    Telegram?: {
      WebApp: TelegramWebApp
    }
  }
}

// Development mode flag
const DEV_MODE = typeof window !== 'undefined' && window.location.hostname === 'localhost'

export function useAuth() {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const initAuth = async () => {
      try {
        // Check if already authenticated
        const response = await apiClient.getMe()
        setUser(response.data)
        setLoading(false)
        return
      } catch (err: any) {
        // Not authenticated, try Telegram or dev mode
      }

      // Development mode: use test auth
      if (DEV_MODE) {
        console.log('🔧 Development mode: using test authentication')
        try {
          const testTelegramId = 123456789
          const testUsername = 'test_user'
          
          try {
            await apiClient.authenticateDev(testTelegramId)
          } catch (loginErr: any) {
            // If login fails, try register
            if (loginErr.response?.status === 404) {
              await apiClient.registerDev(testTelegramId, testUsername)
            } else {
              throw loginErr
            }
          }

          // Fetch user data
          const userResponse = await apiClient.getMe()
          setUser(userResponse.data)
          setLoading(false)
          return
        } catch (err: any) {
          console.error('Dev auth failed:', err)
          setError(err.message || 'Development authentication failed')
          setLoading(false)
          return
        }
      }

      // Production: Try Telegram authentication
      if (typeof window !== 'undefined' && window.Telegram?.WebApp) {
        const webApp = window.Telegram.WebApp
        webApp.ready()

        try {
          await apiClient.authenticateTelegram(webApp.initData)

          // Fetch user data
          const userResponse = await apiClient.getMe()
          setUser(userResponse.data)
          setLoading(false)
        } catch (err: any) {
          setError(err.message || 'Authentication failed')
          setLoading(false)
        }
      } else {
        // Mock auth for development (not real Telegram context)
        try {
          const userResponse = await apiClient.getMe()
          setUser(userResponse.data)
        } catch (err: any) {
          setError('Not authenticated and Telegram WebApp not available')
        }
        setLoading(false)
      }
    }

    initAuth()
  }, [])

  const logout = () => {
    apiClient.clearSession()
    setUser(null)
  }

  return { user, loading, error, logout }
}
