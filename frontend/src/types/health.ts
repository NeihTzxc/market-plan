export interface HealthResponse {
  status: string
  service: string
  version: string
}

export type ConnectionState = 'idle' | 'loading' | 'connected' | 'error'
