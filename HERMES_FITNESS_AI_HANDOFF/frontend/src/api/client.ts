import axios, { AxiosInstance } from 'axios'
import { AuthResponse } from '../types/domain'

class APIClient {
  private client: AxiosInstance
  private sessionToken: string | null = null

  constructor() {
    this.client = axios.create({
      baseURL: '/api',
      timeout: 30000,
    })

    // Add session token to every request
    this.client.interceptors.request.use((config) => {
      if (this.sessionToken) {
        config.headers.Authorization = `Bearer ${this.sessionToken}`
      }
      return config
    })

    // Load session token from localStorage if available
    const storedToken = localStorage.getItem('session_token')
    if (storedToken) {
      this.sessionToken = storedToken
    }
  }

  setSessionToken(token: string) {
    this.sessionToken = token
    localStorage.setItem('session_token', token)
  }

  clearSession() {
    this.sessionToken = null
    localStorage.removeItem('session_token')
  }

  // Auth
  async authenticateTelegram(initData: string): Promise<AuthResponse> {
    const response = await this.client.post<AuthResponse>('/auth/telegram', {
      initData,
    })
    this.setSessionToken(response.data.session_token)
    return response.data
  }

  // User & Profile
  async getMe() {
    return this.client.get('/me')
  }

  async updateProfile(data: any) {
    return this.client.patch('/me/profile', data)
  }

  // Food & Diary
  async getFoodEntries(from: string, to: string) {
    return this.client.get('/food/entries', { params: { from, to } })
  }

  async addFoodEntry(data: any) {
    return this.client.post('/food/entries', data)
  }

  async analyzeFood(imageBase64: string) {
    return this.client.post('/food/analyze-image', {
      image_data: imageBase64,
      consent_to_external_processing: true,
    })
  }

  async getAIJobStatus(jobId: string) {
    return this.client.get(`/food/jobs/${jobId}`)
  }

  async parseTextFood(text: string) {
    return this.client.post('/food/parse-text', {
      text,
      confirm_portion: true,
    })
  }

  async searchFoods(query: string) {
    return this.client.get('/foods/search', { params: { q: query } })
  }

  // Dashboard & Progress
  async getDashboard(date?: string) {
    return this.client.get('/dashboard', { params: { date } })
  }

  async logWeight(weight: number, measuredAt?: string) {
    return this.client.post('/weight', {
      weight_kg: weight,
      measured_at: measuredAt,
    })
  }

  async getStats(period: 'week' | 'month' | 'all' = 'week') {
    return this.client.get('/stats/summary', { params: { period } })
  }

  // Health check
  async healthCheck() {
    return this.client.get('/health/live')
  }

  async healthReady() {
    return this.client.get('/health/ready')
  }
}

export const apiClient = new APIClient()
