<template>
  <div class="container">
    <h1>My Collection</h1>

    <!-- Popcornhour's toolbar: your games by status (the Status button on a game's page), each opening the item list on
         that pill; then the count, the order, View all items and Play next. -->
    <StickyControls v-if="games.length" class="tb">
      <div class="tb-row">
        <nav class="tb-group status-pills" aria-label="Games by status">
          <router-link
            v-for="f in statusPills"
            :key="f.value"
            :to="{ path: '/collection', query: { status: f.value } }"
            class="tb-seg"
            :aria-label="`${f.label}, ${f.count} ${f.count === 1 ? 'game' : 'games'}`"
            :title="`${f.label} (${f.count})`"
          >
            <svg class="pill-icon" :class="{ solid: f.value === 'playing' }" viewBox="0 0 24 24" aria-hidden="true">
              <path v-for="d in f.icon" :key="d" :d="d" />
            </svg>
            <span class="pill-label" aria-hidden="true">{{ f.label }}</span>
            <span class="tb-seg-count" aria-hidden="true">{{ f.count }}</span>
          </router-link>
        </nav>
        <span class="tb-count">
          {{ games.length }} {{ games.length === 1 ? 'item' : 'items' }}<span class="count-more"> · {{ shelf.length }}
          {{ shelf.length === 1 ? 'platform' : 'platforms' }}<template v-if="totalValue"> · {{ money(totalValue, { whole: true }) }}</template></span>
        </span>
        <div class="tb-end">
          <ToolbarMenu
            v-model="sortBy"
            :options="ORDERS"
            title="Order platforms"
            :aria-label="`Order platforms: ${ORDERS.find(o => o.value === sortBy)?.label}`"
          />
          <router-link to="/collection" class="tb-pill" aria-label="View all items">View all</router-link>
          <!-- The Play next queue (a list you drag into order), last on the row. -->
          <router-link
            to="/play-next"
            class="tb-pill play-next-pill"
            :title="`Play next (${playNextCount})`"
            :aria-label="`Play next, ${playNextCount} ${playNextCount === 1 ? 'game' : 'games'}`"
          >
            <svg class="pill-icon" viewBox="0 0 24 24" aria-hidden="true"><path v-for="d in PLAY_NEXT.icon" :key="d" :d="d" /></svg>
            <span class="pill-label" aria-hidden="true">Play next</span>
            <span v-if="playNextCount" class="tb-seg-count" aria-hidden="true">{{ playNextCount }}</span>
          </router-link>
        </div>
      </div>
    </StickyControls>

    <div v-if="loading && !games.length" class="loading">Loading collection...</div>

    <div v-else-if="loadError && !games.length" class="empty">
      <h3>Couldn't load your collection</h3>
      <p class="mb-2">The server didn't answer properly. {{ loadError.message }}</p>
      <button type="button" class="btn btn-primary" @click="store.refresh()">Try again</button>
    </div>

    <div v-else-if="!games.length" class="empty">
      <h3>Your collection is empty</h3>
      <p class="mb-2">Add your first item or import from CSV</p>
      <router-link to="/add" class="btn btn-primary">+ Add Item</router-link>
    </div>

    <template v-else>
      <section v-if="currentGen.length" class="shelf">
        <h2 class="shelf-title">Current generation</h2>
        <div class="platform-grid">
          <PlatformCard v-for="p in currentGen" :key="p.key" :platform="p" :photos="consolePhotos" />
        </div>
      </section>

      <section v-if="others.length" class="shelf">
        <h2 v-if="currentGen.length" class="shelf-title">More platforms</h2>
        <div class="platform-grid">
          <PlatformCard v-for="p in others" :key="p.key" :platform="p" :photos="consolePhotos" />
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useGameStore } from '../stores/useGameStore'
import { money } from '../utils/money'
import PlatformCard from '../components/PlatformCard.vue'
import StickyControls from '../components/StickyControls.vue'
import ToolbarMenu from '../components/ToolbarMenu.vue'
import { platformInfo } from '../utils/platformCatalog'
import { PLATFORM_ICONS } from '../utils/platformIcons'
import { loadUiPrefs } from '../utils/uiPreferences'
import { PLAY_NEXT, STATUS_FILTERS, matchesStatusFilter, playNextQueue } from '../utils/playStatus'

const SORT_KEY = 'collectabase_platform_sort'
// The order of the platforms after the current generation's (Lucide icons: calendar-plus, list, dollar-sign, type).
const ORDERS = [
  { value: 'newest', label: 'Newest first', icon: 'M8 2v4M16 2v4M21 13V6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h8M3 10h18M16 19h6M19 16v6' },
  { value: 'count', label: 'Most items', icon: 'M3 12h.01M3 18h.01M3 6h.01M8 12h13M8 18h13M8 6h13' },
  { value: 'value', label: 'Highest value', icon: 'M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6' },
  { value: 'name', label: 'Name A–Z', icon: 'M4 7V4h16v3M9 20h6M12 4v16' },
]
const SORTS = ORDERS.map(o => o.value)

// Settings -> Appearance -> Console photos (read once: changing it means visiting Settings, which remounts this page).
const consolePhotos = loadUiPrefs().consolePhotos

const store = useGameStore()
const { collection: games, platformMap, loading, error: loadError } = storeToRefs(store)

const sortBy = ref(readSort())
watch(sortBy, (v) => {
  try { localStorage.setItem(SORT_KEY, v) } catch { /* private mode: the choice just isn't remembered */ }
})

function readSort() {
  try {
    const saved = localStorage.getItem(SORT_KEY)
    return SORTS.includes(saved) ? saved : 'newest'
  } catch {
    return 'newest'
  }
}

function valueOf(g) {
  const n = Number(g.current_value)
  return Number.isFinite(n) ? n : 0
}

/** One entry per platform the collection has items on, plus "No platform" for items without one. */
const shelf = computed(() => {
  const byKey = new Map()
  for (const g of games.value) {
    const id = g.platform_id
    const key = id == null ? 'none' : String(id)
    let entry = byKey.get(key)
    if (!entry) {
      const name = id == null ? 'No platform' : (platformMap.value[id]?.name || g.platform_name || 'Unknown platform')
      entry = {
        key,
        name,
        manufacturer: id == null ? null : platformMap.value[id]?.manufacturer || null,
        to: { path: '/collection', query: { platform: key } },
        count: 0,
        value: 0,
        ...(id == null ? { year: null, current: false, icon: PLATFORM_ICONS.none, image: null, brand: null } : platformInfo(name)),
      }
      byKey.set(key, entry)
    }
    entry.count += 1
    entry.value += valueOf(g)
  }
  return [...byKey.values()]
})

const totalValue = computed(() => shelf.value.reduce((sum, p) => sum + p.value, 0))

const currentGen = computed(() =>
  shelf.value.filter(p => p.current).sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }))
)

const others = computed(() => {
  const list = shelf.value.filter(p => !p.current)
  const byName = (a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base' })
  const sorters = {
    // Platforms we don't know a year for (PC, custom ones) go after the dated ones; "No platform" always last.
    newest: (a, b) => (b.year ?? -1) - (a.year ?? -1) || b.count - a.count || byName(a, b),
    count: (a, b) => b.count - a.count || byName(a, b),
    value: (a, b) => b.value - a.value || b.count - a.count || byName(a, b),
    name: byName,
  }
  return list.sort((a, b) => {
    if (a.key === 'none' || b.key === 'none') return (a.key === 'none') - (b.key === 'none')
    return sorters[sortBy.value](a, b)
  })
})

// Every status pill but All (that is "View all items").
const statusPills = computed(() =>
  STATUS_FILTERS.filter(f => f.value).map(f => ({ ...f, count: games.value.filter(g => matchesStatusFilter(g, f.value)).length }))
)

// The Play next button's count: the backlog games queued to play next.
const playNextCount = computed(() => playNextQueue(games.value).length)

onMounted(() => store.load())
</script>

<style scoped>
/* The toolbar (style.css .tb; on a phone StickyControls sets the bar's own spacing). */
@media (min-width: 769px) {
  .tb {
    margin-top: 1.25rem;
    margin-bottom: 1.75rem;
  }
}

/* The status pills, as the item list's (GamesList.vue), here as links: none is picked, each opens that list. */
.status-pills .tb-seg {
  gap: 0.4rem;
}

.pill-icon {
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 2.4;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.pill-icon.solid {
  fill: currentColor;
}

/* On a phone each pill is its icon and count (the name is in its label and tooltip), so all five fit on one line. */
@media (max-width: 768px) {
  .status-pills .tb-seg {
    padding-inline: 0.5rem;
  }

  .pill-label {
    display: none;
  }

  /* Play next keeps its name on a phone: it's a page of its own, not a filter. */
  .play-next-pill .pill-label {
    display: inline;
  }

  /* Just the item count beside the pills; the platforms and value are on wider screens. */
  .count-more {
    display: none;
  }
}

.shelf + .shelf {
  margin-top: 2.25rem;
}

.shelf-title {
  font-size: 0.8rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-muted);
  margin-bottom: 0.875rem;
}

/* Three across at every width, a phone included. */
.platform-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.25rem;
}

@media (max-width: 639px) {
  .platform-grid {
    gap: 0.625rem;
  }
}
</style>
