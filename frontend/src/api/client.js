import axios from 'axios'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/+$/, '')

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

export function extractApiError(error) {
  if (error?.response?.data?.error) {
    const err = error.response.data.error
    if (err.details && typeof err.details === 'object') {
      const firstKey = Object.keys(err.details)[0]
      const firstVal = err.details[firstKey]
      const detailText = Array.isArray(firstVal) ? firstVal[0] : String(firstVal)
      if (detailText && typeof detailText === 'string') {
        return `${err.message} (${detailText})`
      }
    }
    return err.message || 'Request failed.'
  }
  if (error?.code === 'ECONNABORTED') {
    return 'Request timed out while contacting routing or weather services. Please try again.'
  }
  if (error?.message) {
    return error.message
  }
  return 'Unable to communicate with Spotter Route Intelligence API.'
}

export async function fetchHealth() {
  const { data } = await apiClient.get('/health/')
  return data
}

export async function fetchSampleScenarios() {
  const { data } = await apiClient.get('/samples/')
  return data.scenarios || []
}

export async function analyzeRoutes(payload) {
  const { data } = await apiClient.post('/analyze/', payload)
  return data
}
