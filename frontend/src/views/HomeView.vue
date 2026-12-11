<script setup lang="ts">
import { onMounted } from 'vue'

import HealthStatusCard from '@/components/HealthStatusCard.vue'
import { useHealthStore } from '@/stores/health'

const healthStore = useHealthStore()

onMounted(() => {
  void healthStore.checkHealth()
})
</script>

<template>
  <section class="home-page">
    <div class="hero">
      <p class="hero__eyebrow">Personal Supermarket Shopping Planner</p>
      <h1 class="hero__title">MarketPlan</h1>
      <p class="hero__description">
        Discover supermarket products, filter by detailed attributes, compare prices, organize
        shopping lists, and plan your budget before heading to the store.
      </p>
    </div>

    <HealthStatusCard
      :state="healthStore.state"
      :health="healthStore.health"
      :error-message="healthStore.errorMessage"
      @refresh="healthStore.checkHealth"
    />
  </section>
</template>

<style scoped>
.home-page {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.hero {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.hero__eyebrow {
  margin: 0;
  font-size: 0.8rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--mp-primary);
}

.hero__title {
  margin: 0;
  font-size: clamp(1.75rem, 4vw, 2.25rem);
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--mp-text);
}

.hero__description {
  margin: 0;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--mp-muted);
}
</style>
