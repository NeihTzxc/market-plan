<script setup lang="ts">
import { RouterLink } from 'vue-router'
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="app-header__inner">
        <RouterLink to="/" class="brand-link">
          <img src="/favicon.svg" alt="" width="28" height="28" class="brand-icon" />
          <span class="brand-name">MarketPlan</span>
        </RouterLink>
      </div>
    </header>

    <main class="app-main">
      <div class="app-container">
        <slot />
      </div>
    </main>
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100dvh;
  display: flex;
  flex-direction: column;
  background-color: var(--mp-bg);
}

.app-header {
  position: sticky;
  top: 0;
  z-index: 10;
  background-color: var(--mp-surface);
  border-bottom: 1px solid var(--mp-border);
}

.app-header__inner {
  width: 100%;
  max-width: 720px;
  margin: 0 auto;
  padding: 0.875rem 1rem;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.brand-link {
  display: inline-flex;
  align-items: center;
  gap: 0.625rem;
  text-decoration: none;
  color: var(--mp-text);
}

.brand-icon {
  display: block;
  border-radius: 6px;
}

.brand-name {
  font-size: 1.125rem;
  font-weight: 700;
  letter-spacing: -0.01em;
}

.app-main {
  flex: 1;
  display: flex;
  justify-content: center;
  padding: 1.5rem 1rem 2.5rem;
}

.app-container {
  width: 100%;
  max-width: 720px;
}

@media (min-width: 640px) {
  .app-main {
    padding: 2.5rem 1.5rem 3rem;
  }
}
</style>
