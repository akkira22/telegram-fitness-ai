import { useState, useEffect } from 'react'
import { apiClient } from '../api/client'
import { User } from '../types/domain'
import {
  isTelegramWebApp,
  initTelegramWebApp,
  getTelegramInitData,
  applyTelegramTheme
} from '../utils/telegram'

// Development mode flag
const DEV_MODE = typeof window !== 'undefined' && window.location.hostname === 'localhost'

export function useAuth() {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const initAuth = async () => {
      console.log('🔐 Initializing authentication...')
      
      // Initialize Telegram WebApp if available
      const webApp = initTelegramWebApp()
      if (webApp) {
        console.log('✅ Telegram WebApp initialized')
        console.log('Theme:', webApp.colorScheme)
        console.log('Platform:', webApp.platform)
        
        // Apply Telegram theme
        applyTelegramTheme()
      }

      // Check if already authenticated (token in localStorage)
      try {
        console.log('Checking existing session...')
        const response = await apiClient.getMe()
        console.log('✅ Authenticated with existing session')
        setUser(response.data)
        setLoading(false)
        return
      } catch (err: any) {
        console.log('No existing session, starting authentication flow...')
      }

      // Development mode: use test auth
      if (DEV_MODE) {
        console.log('🔧 Development mode: using test authentication')
        try {
          const testTelegramId = 123456789
          const testUsername = 'test_user'
          
          try {
            console.log('Trying to login with test user...')
            await apiClient.authenticateDev(testTelegramId)
          } catch (loginErr: any) {
            // If login fails, try register
            if (loginErr.response?.status === 404) {
              console.log('User not found, registering...')
              await apiClient.registerDev(testTelegramId, testUsername)
            } else {
              throw loginErr
            }
          }

          // Fetch user data
          const userResponse = await apiClient.getMe()
          console.log('✅ Dev authentication successful')
          setUser(userResponse.data)
          setLoading(false)
          return
        } catch (err: any) {
          console.error('❌ Dev auth failed:', err)
          setError(err.message || 'Development authentication failed')
          setLoading(false)
          return
        }
      }

      // Production: Try Telegram authentication
      if (isTelegramWebApp()) {
        console.log('🚀 Authenticating with Telegram Mini App...')
        
        try {
          const initData = getTelegramInitData()
          
          if (!initData) {
            throw new Error('No initData from Telegram WebApp')
          }
          
          console.log('Sending initData to backend...')
          await apiClient.authenticateTelegram(initData)

          // Fetch user data
          const userResponse = await apiClient.getMe()
          console.log('✅ Telegram authentication successful')
          setUser(userResponse.data)
          setLoading(false)
        } catch (err: any) {
          console.error('❌ Telegram auth failed:', err)
          setError(err.message || 'Authentication failed')
          setLoading(false)
        }
      } else {
        // Not in Telegram and not in dev mode
        console.error('❌ Not running in Telegram WebApp and not in dev mode')
        setError('This app must be opened through Telegram')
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
