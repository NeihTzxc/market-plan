import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createVuesticEssential } from 'vuestic-ui'

import * as healthService from '@/services/health'
import HomeView from '@/views/HomeView.vue'

describe('HomeView', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.restoreAllMocks()
  })

  it('displays application metadata and connected backend status', async () => {
    vi.spyOn(healthService, 'fetchHealthStatus').mockResolvedValue({
      status: 'ok',
      service: 'market-plan',
      version: '0.1.0',
    })

    const wrapper = mount(HomeView, {
      global: {
        plugins: [createPinia(), createVuesticEssential()],
      },
    })

    await flushPromises()

    expect(wrapper.text()).toContain('MarketPlan')
    expect(wrapper.text()).toContain('Personal Supermarket Shopping Planner')
    expect(wrapper.text()).toContain('Connected')
    expect(wrapper.text()).toContain('market-plan')
    expect(wrapper.text()).toContain('0.1.0')
  })

  it('displays error state when backend health check fails', async () => {
    vi.spyOn(healthService, 'fetchHealthStatus').mockRejectedValue(new Error('Network Error'))

    const wrapper = mount(HomeView, {
      global: {
        plugins: [createPinia(), createVuesticEssential()],
      },
    })

    await flushPromises()

    expect(wrapper.text()).toContain('Unavailable')
    expect(wrapper.text()).toContain('Network Error')
  })
})
