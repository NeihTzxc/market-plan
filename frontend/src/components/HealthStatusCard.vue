<script setup lang="ts">
import { computed } from 'vue'
import { VaAlert, VaBadge, VaButton, VaCard, VaCardContent, VaCardTitle } from 'vuestic-ui'

import type { ConnectionState, HealthResponse } from '@/types/health'

const props = defineProps<{
  state: ConnectionState
  health: HealthResponse | null
  errorMessage: string | null
}>()

const emit = defineEmits<{
  refresh: []
}>()

const statusLabel = computed(() => {
  switch (props.state) {
    case 'connected':
      return 'Connected'
    case 'loading':
      return 'Checking'
    case 'error':
      return 'Unavailable'
    default:
      return 'Pending'
  }
})

const statusColor = computed(() => {
  switch (props.state) {
    case 'connected':
      return 'success'
    case 'loading':
      return 'info'
    case 'error':
      return 'danger'
    default:
      return 'secondary'
  }
})
</script>

<template>
  <VaCard outlined class="status-card">
    <VaCardTitle class="status-card__header">
      <span>Backend Connection</span>
      <VaBadge :text="statusLabel" :color="statusColor" />
    </VaCardTitle>

    <VaCardContent class="status-card__content">
      <div v-if="state === 'connected' && health" class="status-details">
        <div class="status-row">
          <span class="status-key">Status</span>
          <span class="status-value">{{ health.status }}</span>
        </div>
        <div class="status-row">
          <span class="status-key">Service</span>
          <span class="status-value">{{ health.service }}</span>
        </div>
        <div class="status-row">
          <span class="status-key">Version</span>
          <span class="status-value">{{ health.version }}</span>
        </div>
      </div>

      <VaAlert v-else-if="state === 'error'" color="danger" outline class="status-alert">
        {{ errorMessage || 'Could not reach the backend health endpoint.' }}
      </VaAlert>

      <p v-else class="status-placeholder">Checking backend API connectivity...</p>

      <div class="status-actions">
        <VaButton
          preset="secondary"
          size="small"
          :loading="state === 'loading'"
          @click="emit('refresh')"
        >
          Refresh Status
        </VaButton>
      </div>
    </VaCardContent>
  </VaCard>
</template>

<style scoped>
.status-card {
  border-radius: 12px;
  background-color: var(--mp-surface);
}

.status-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  font-size: 0.95rem;
  font-weight: 600;
}

.status-card__content {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.status-details {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.status-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.92rem;
  padding-bottom: 0.45rem;
  border-bottom: 1px solid var(--mp-border);
}

.status-row:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.status-key {
  color: var(--mp-muted);
}

.status-value {
  font-weight: 600;
  color: var(--mp-text);
}

.status-placeholder {
  margin: 0;
  font-size: 0.92rem;
  color: var(--mp-muted);
}

.status-actions {
  display: flex;
  justify-content: flex-end;
}
</style>
