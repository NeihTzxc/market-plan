import { defineStore } from 'pinia'
import { ref } from 'vue'

import { fetchHealthStatus } from '@/services/health'
import type { ConnectionState, HealthResponse } from '@/types/health'

export const useHealthStore = defineStore('health', () => {
  const state = ref<ConnectionState>('idle')
  const health = ref<HealthResponse | null>(null)
  const errorMessage = ref<string | null>(null)

  async function checkHealth(): Promise<void> {
    state.value = 'loading'
    errorMessage.value = null

    try {
      health.value = await fetchHealthStatus()
      state.value = 'connected'
    } catch (error) {
      health.value = null
      state.value = 'error'
      errorMessage.value =
        error instanceof Error ? error.message : 'Unable to reach the backend API.'
    }
  }

  return {
    state,
    health,
    errorMessage,
    checkHealth,
  }
})
