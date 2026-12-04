<template>
  <div class="container settings-menu">
    <!-- The bottom bar's Settings tab: the collection's tools, then one row per page of the app's settings
         (as Popcornhour's Settings menu). -->
    <header class="menu-header">
      <h1>Settings</h1>
      <p class="menu-intro">Collection tools, data and the app's settings.</p>
    </header>

    <section v-for="group in groups" :key="group.title" class="menu-group">
      <h2 class="menu-group-title">{{ group.title }}</h2>
      <nav class="menu-list-rows">
        <router-link v-for="row in group.rows" :key="row.to" :to="row.to" class="menu-row">
          <span class="menu-row-icon" aria-hidden="true">{{ row.icon }}</span>
          <span class="menu-row-copy">
            <span class="menu-row-title">{{ row.title }}</span>
            <span class="menu-row-hint">{{ row.hint }}</span>
          </span>
          <svg class="menu-row-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg>
        </router-link>
      </nav>
    </section>
  </div>
</template>

<script setup>
import { SETTINGS_SECTIONS } from '../utils/settingsSections'

const app = SETTINGS_SECTIONS.map(s => ({ to: `/settings/${s.id}`, icon: s.icon, title: s.title, hint: s.hint }))
const backup = app.find(r => r.to === '/settings/backup')

const groups = [
  {
    title: 'Collection',
    rows: [
      { to: '/stats', icon: '📈', title: 'Stats', hint: 'Value, platforms and history' },
      { to: '/prices', icon: '💰', title: 'Prices', hint: 'Browse the price catalog' },
      { to: '/lots', icon: '📦', title: 'Lots & Resale', hint: 'Bundle cost basis and sales' },
    ],
  },
  {
    title: 'Data',
    rows: [
      { to: '/import', icon: '🧾', title: 'Import / Export', hint: 'CSV, CLZ and My Game Collection' },
      backup,
    ],
  },
  { title: 'App', rows: app.filter(r => r !== backup) },
]
</script>

<style scoped>
.settings-menu {
  max-width: 48rem;
}

.menu-header h1 {
  margin: 0;
}

.menu-intro {
  margin: 0.25rem 0 0;
  color: var(--text-muted);
  font-size: 0.9rem;
}

.menu-group {
  margin-top: 1.5rem;
}

.menu-group-title {
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-muted);
  margin: 0 0 0.5rem 0.25rem;
}

/* One rounded box per group, rows divided by a thin line. */
.menu-list-rows {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border-radius: 1rem;
  border: 1px solid var(--glass-border);
  background: var(--bg-light);
}

.menu-row {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.9rem 1.25rem;
  color: var(--text);
  text-decoration: none;
  transition: background-color 0.15s ease;
}

.menu-row + .menu-row {
  border-top: 1px solid var(--glass-border);
}

@media (hover: hover) {
  .menu-row:hover {
    background: rgba(255, 255, 255, 0.04);
  }
}

.menu-row:active {
  background: rgba(255, 255, 255, 0.07);
}

.menu-row-icon {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 2.25rem;
  height: 2.25rem;
  border-radius: 999px;
  background: color-mix(in srgb, var(--primary) 15%, transparent);
  font-size: 1rem;
}

.menu-row-copy {
  flex: 1;
  min-width: 0;
}

.menu-row-title {
  display: block;
  font-size: 0.92rem;
  font-weight: 600;
}

.menu-row-hint {
  display: block;
  font-size: 0.78rem;
  color: var(--text-muted);
}

.menu-row-chevron {
  flex-shrink: 0;
  width: 1.25rem;
  height: 1.25rem;
  color: var(--text-muted);
}
</style>
