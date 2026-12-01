import { useState, useEffect } from 'react'
import { apiClient } from '../api/client'
import { DashboardData } from '../types/domain'

export function useDashboard(date?: string) {
  const [dashboard, setDashboard] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        setLoading(true)
        const response = await apiClient.getDashboard(date)
        setDashboard(response.data)
        setError(null)
      } catch (err: any) {
        setError(err.message || 'Failed to fetch dashboard')
      } finally {
        setLoading(false)
      }
    }

    fetchDashboard()
  }, [date])

  const refresh = async () => {
    try {
      setLoading(true)
      const response = await apiClient.getDashboard(date)
      setDashboard(response.data)
      setError(null)
    } catch (err: any) {
      setError(err.message || 'Failed to refresh dashboard')
    } finally {
      setLoading(false)
    }
  }

  return { dashboard, loading, error, refresh }
}
