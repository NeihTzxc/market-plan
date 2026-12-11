import { apiClient } from '@/services/api'
import type { HealthResponse } from '@/types/health'

export async function fetchHealthStatus(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>('/health')
  return data
}
