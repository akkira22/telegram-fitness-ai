import { useState } from 'react'
import { apiClient } from '../api/client'
import { AIJob } from '../types/domain'

export function useFoodAnalysis() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const analyzeImage = async (imageBase64: string): Promise<string> => {
    try {
      setLoading(true)
      setError(null)

      const response = await apiClient.analyzeFood(imageBase64)
      return response.data.job_id
    } catch (err: any) {
      const message = err.message || 'Failed to analyze image'
      setError(message)
      throw err
    } finally {
      setLoading(false)
    }
  }

  const checkJobStatus = async (jobId: string): Promise<AIJob> => {
    try {
      const response = await apiClient.getAIJobStatus(jobId)
      return response.data
    } catch (err: any) {
      setError(err.message || 'Failed to check job status')
      throw err
    }
  }

  const parseText = async (text: string) => {
    try {
      setLoading(true)
      setError(null)

      const response = await apiClient.parseTextFood(text)
      return response.data
    } catch (err: any) {
      setError(err.message || 'Failed to parse text')
      throw err
    } finally {
      setLoading(false)
    }
  }

  return { analyzeImage, checkJobStatus, parseText, loading, error }
}
