<template>
  <!-- A quick sideways flick anywhere on the page moves one status pill along, as on Popcornhour. -->
  <div
    class="container"
    :class="{ swipeable: !selectedCompany }"
    @touchstart.passive="onTouchStart"
    @touchend="onTouchEnd"
    @touchcancel="onTouchCancel"
  >
    <router-link to="/library" class="back-link">‹ All platforms</router-link>
    <h1>{{ heading }}</h1>

    <!-- Popcornhour's toolbar: the search pill, then one row with the pills (a company's page: what you have by them or
         everything they've made; otherwise your games by status), the count and the sort pill. -->
    <StickyControls class="tb">
      <div class="tb-search">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="8" /><path d="m21 21-4.3-4.3" /></svg>
        <input
          ref="searchRef"
          v-model="search"
          type="search"
          :placeholder="showingAll ? 'Search their games…' : 'Search collection…'"
          :aria-label="showingAll ? 'Search their games' : 'Search collection'"
        />
        <button v-if="search" type="button" class="tb-search-clear" aria-label="Clear search" @click="clearSearch">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12" /></svg>
        </button>
      </div>

      <div class="tb-row">
        <!-- A company's page: what you have by them, or everything they've developed or published (from IGDB). -->
        <div v-if="selectedCompany" class="tb-group" role="tablist" aria-label="Show">
          <button
            type="button"
            role="tab"
            class="tb-seg"
            :class="{ active: !showingAll }"
            :aria-selected="!showingAll"
            @click="setScope('mine')"
          >
            In my collection <span class="tb-seg-count">{{ platformGames.length }}</span>
          </button>
          <button
            type="button"
            role="tab"
            class="tb-seg"
            :class="{ active: showingAll }"
            :aria-selected="showingAll"
            @click="setScope('all')"
          >
            All games <span v-if="catalogue" class="tb-seg-count">{{ catalogueGames.length }}</span>
          </button>
        </div>

        <!-- Where you are with each game (the Status button on its page): Backlog is the games with no status yet. Kept
             in the address (?status=), so Back returns to the same pill. -->
        <div v-else class="tb-group status-pills" role="tablist" aria-label="Status">
          <button
            v-for="f in STATUS_FILTERS"
            :key="f.value"
            type="button"
            role="tab"
            class="tb-seg"
            :class="{ active: statusFilter === f.value }"
            :aria-selected="statusFilter === f.value"
            :aria-label="`${f.label}, ${statusCounts[f.value]}`"
            :title="`${f.label} (${statusCounts[f.value]})`"
            @click="setStatusFilter(f.value)"
          >
            <svg v-if="f.icon" class="pill-icon" :class="{ solid: f.value === 'playing' }" viewBox="0 0 24 24" aria-hidden="true">
              <path v-for="d in f.icon" :key="d" :d="d" />
            </svg>
            <span class="pill-label" aria-hidden="true"><span>{{ f.label }}</span></span>
            <span class="tb-seg-count pill-count" aria-hidden="true">{{ statusCounts[f.value] }}</span>
          </button>
        </div>

        <template v-if="showingAll ? catalogueGames.length : statusGames.length">
          <span class="tb-count">{{ countLabel }}</span>
          <div v-if="!showingAll" class="tb-end sort-menu">
            <!-- How it plays (?players=couch&view=first_person): one pick from each section, tapped again to drop it. -->
            <ToolbarMenu
              :options="playOptions"
              :active-values="[playersFilter, viewFilter].filter(Boolean)"
              :label="playFilterLabel"
              :icon="PLAY_ICONS.filter"
              :highlighted="playFilterOn"
              title="How it plays"
              :aria-label="playFilterOn ? `How it plays: ${playFilterLabel}` : 'Filter by how it plays'"
              @update:model-value="pickPlayFilter"
            />
            <ToolbarMenu
              :options="sortOptions"
              :model-value="activeSort.id"
              :direction="sortDir"
              title="Sort"
              :aria-label="`Sort: ${activeSort.label}, ${sortDir === 'desc' ? 'descending' : 'ascending'}`"
              @update:model-value="pickSort"
              @flip="toggleDir"
            />
          </div>
        </template>
      </div>
    </StickyControls>

    <!-- Everything the company has made, newest first; the ones you have are marked and open your item. -->
    <template v-if="showingAll">
      <div v-if="!loaded || catalogueLoading" class="loading">Loading {{ heading }}'s games...</div>
      <div v-else-if="catalogueError" class="empty">
        <h3>Couldn't load their games</h3>
        <p>{{ catalogueError }}</p>
      </div>
      <div v-else-if="catalogueShown.length === 0" class="empty">
        <h3>No games found</h3>
        <p>{{ query ? 'Nothing matches your search.' : 'IGDB has no games listed for this company.' }}</p>
      </div>
      <div v-else class="grid">
        <div v-for="g in catalogueDrawn" :key="g.igdb_id" class="game-card" :class="{ 'not-owned': !g.ownedId }">
          <div class="cover">
            <img v-if="g.cover_url" :src="g.cover_url" alt="" class="cover-image" loading="lazy" decoding="async" />
            <span v-else>🎮</span>
          </div>
          <span v-if="g.ownedId" class="owned-badge">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5" /></svg>
            Owned
          </span>
          <div class="info">
            <h3 :title="g.title">{{ g.title }}</h3>
            <p class="text-muted catalogue-line">{{ catalogueLine(g) }}</p>
          </div>
          <router-link v-if="g.ownedId" :to="`/game/${g.ownedId}`" class="card-link" :aria-label="g.title" />
        </div>
      </div>
      <!-- Scrolling near this draws the next batch; it can be tapped too. -->
      <div v-if="catalogueDrawn.length < catalogueShown.length" ref="moreRef" class="catalogue-more">
        <button type="button" class="more-btn" @click="catalogueLimit += CATALOGUE_BATCH">
          Show more ({{ catalogueShown.length - catalogueDrawn.length }} left)
        </button>
      </div>
    </template>

    <!-- Changing pill slides the list across, as on Popcornhour: the list you left (a copy of its first screenful)
         slides out one way while the new one slides in from the side its pill is on. -->
    <div v-else class="slide-box">
      <div
        v-if="leaving"
        aria-hidden="true"
        inert
        class="slide-leaving"
        :class="leaving.dir === 'right' ? 'slide-out-left' : 'slide-out-right'"
        @animationend.self="leaving = null"
        v-html="leaving.html"
      />
      <div :key="statusFilter" :class="slideInClass" @animationend.self="endFlick">
        <div v-if="loading" class="loading">Loading games...</div>

        <div v-else-if="filteredGames.length === 0" class="empty">
          <h3>No games found</h3>
          <p v-if="playFilterOn">
            Nothing here {{ query ? 'matches your search and plays' : 'plays' }} that way.
            <template v-if="playModesUnknown">
              {{ playModesUnknown }} {{ playModesUnknown === 1 ? "game hasn't" : "games haven't" }} been looked up yet: they're
              filled in from IGDB in the background, or when you open them.
            </template>
            <button type="button" class="link-btn" @click="clearPlayFilters">Clear the filter</button>
          </p>
          <p v-else-if="query">Nothing matches your search.</p>
          <p v-else-if="statusFilter">{{ statusEmptyText }}</p>
          <p v-else>Add your first game or import from CSV</p>
        </div>

        <div v-else ref="gridRef" class="grid">
          <div v-for="game in shownGames" :key="game.id" class="game-card" @click="markHeroPoster($event.currentTarget)">
            <!-- data-hero: this cover grows into the cover on the item's page (utils/viewTransitions.js) -->
            <div class="cover" :data-hero="`game:${game.id}`">
              <img
                v-if="coverSrc(game)"
                :src="coverSrc(game)"
                class="cover-image"
                loading="lazy"
                decoding="async"
                @error="markBroken(game.id)"
              />
              <span v-else>{{ coverEmoji(game.item_type) }}</span>
            </div>
            <PosterScore :scores="game.scores" />
            <PosterStatus :item="game" />
            <PosterTime :time-to-beat="game.time_to_beat" />
            <div class="info">
              <h3>{{ game.title }}</h3>
              <p class="text-muted">{{ game.platform_name }}</p>
              <div class="meta">
                <span v-if="game.condition" class="badge">{{ game.condition }}</span>
                <span v-if="game.completeness" class="badge">{{ game.completeness }}</span>
                <span v-if="game.item_type" class="badge type-badge">{{ typeLabel(game.item_type) }}</span>
              </div>
              <p v-if="game.current_value" class="value">{{ money(game.current_value) }}</p>
            </div>
            <router-link :to="`/game/${game.id}`" class="card-link"></router-link>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { lookupApi } from '../api'
import { money } from '../utils/money'
import StickyControls from '../components/StickyControls.vue'
import ToolbarMenu from '../components/ToolbarMenu.vue'
import { scrollBox } from '../utils/scrollBox'
import { useGameStore } from '../stores/useGameStore'
import { coverEmoji, makeFallbackCoverDataUrl, needsAutoCover } from '../utils/coverFallback'
import { storeToRefs } from 'pinia'
import { markHeroPoster } from '../utils/viewTransitions'
import PosterScore from '../components/PosterScore.vue'
import PosterStatus from '../components/PosterStatus.vue'
import PosterTime from '../components/PosterTime.vue'
import { companyAliases, companyKey, companyName } from '../utils/companies'
import { PLAY_STATUSES, STATUS_FILTERS, isPlayable, matchesStatusFilter } from '../utils/playStatus'
import { PLAY_ICONS, PLAYER_FILTERS, VIEW_FILTERS, parsePlayModes } from '../utils/playModes'

const store = useGameStore()
const { collection: games, platformMap, loading, loaded } = storeToRefs(store)
const route = useRoute()
const router = useRouter()

const search = ref('')

// The platform comes from the URL (?platform=<id>, or "none" for items without one), set by the card picked on the
// platforms page. There is no platform picker here: Back to the platforms page picks another.
const selectedPlatform = computed(() => String(route.query.platform ?? ''))
// ?company=<name>, from a developer or publisher link on an item's page: everything that company developed or published,
// under any of its names (utils/companies.js).
const selectedCompany = computed(() => String(route.query.company ?? '').trim())
const companyMatch = computed(() => (selectedCompany.value ? companyKey(selectedCompany.value) : ''))

const heading = computed(() => {
  if (selectedCompany.value) return companyName(selectedCompany.value)
  const id = selectedPlatform.value
  if (!id) return 'All items'
  if (id === 'none') return 'No platform'
  return platformMap.value[id]?.name || 'My Collection'
})
const brokenCoverIds = ref({})
const searchRef = ref(null)

// Lucide icon paths (calendar-plus, type, dollar-sign, calendar, timer, gamepad-2), drawn as stroked inline SVGs.
const SORTS = [
  { id: 'added', label: 'Date added', dir: 'desc', icon: 'M8 2v4M16 2v4M21 13V6a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h8M3 10h18M16 19h6M19 16v6' },
  { id: 'title', label: 'Title A–Z', dir: 'asc', icon: 'M4 7V4h16v3M9 20h6M12 4v16' },
  { id: 'value', label: 'Value', dir: 'desc', icon: 'M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6' },
  { id: 'released', label: 'Release date', dir: 'desc', icon: 'M8 2v4M16 2v4M3 10h18M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z' },
  { id: 'beat', label: 'Time to beat', dir: 'asc', icon: 'M10 2h4M12 14l3-3M12 22a8 8 0 1 0 0-16 8 8 0 0 0 0 16z' },
  { id: 'platform', label: 'Platform', dir: 'asc', icon: 'M6 11h4M8 9v4M15 12h.01M18 10h.01M17.32 5H6.68a4 4 0 0 0-3.978 3.59c-.006.052-.01.101-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258-.007-.05-.011-.1-.017-.151A4 4 0 0 0 17.32 5z' },
]
// On one platform's page every item shares the platform, so sorting by it only makes sense on "All items".
const sorts = computed(() => (selectedPlatform.value ? SORTS.filter(s => s.id !== 'platform') : SORTS))
const sortOptions = computed(() => sorts.value.map(s => ({ value: s.id, label: s.label, icon: s.icon })))
const sortBy = ref('added')
const sortDir = ref('desc')
const activeSort = computed(() => sorts.value.find(s => s.id === sortBy.value) ?? sorts.value[0])

function pickSort(id) {
  // Picking a new order starts in its natural direction (newest first, A–Z, most valuable first).
  if (id !== sortBy.value) sortDir.value = SORTS.find(s => s.id === id)?.dir ?? 'asc'
  sortBy.value = id
}

function toggleDir() {
  sortDir.value = sortDir.value === 'desc' ? 'asc' : 'desc'
}

function clearSearch() {
  search.value = ''
  searchRef.value?.focus()
}

const byCompany = (g) =>
  (!!g.developer && companyKey(g.developer) === companyMatch.value) ||
  (!!g.publisher && companyKey(g.publisher) === companyMatch.value)

/** Everything on this page's platform (and by its company, if there is one), before the search. */
const platformGames = computed(() =>
  games.value.filter(g => (!selectedPlatform.value ||
    (selectedPlatform.value === 'none' ? g.platform_id == null : String(g.platform_id) === selectedPlatform.value)) &&
    (!companyMatch.value || byCompany(g)))
)

// ── Status pills (?status=backlog|playing|completed|paused|dropped; none is All) ──
const statusFilter = computed(() => {
  const value = String(route.query.status ?? '')
  return !selectedCompany.value && STATUS_FILTERS.some(f => f.value === value) ? value : ''
})

function setStatusFilter(value) {
  const from = STATUS_FILTERS.findIndex(f => f.value === statusFilter.value)
  const to = STATUS_FILTERS.findIndex(f => f.value === value)
  if (to < 0 || to === from) return
  const html = snapshotOf(gridRef.value)
  if (html) {
    // The new list is drawn from its top, so start there (as Popcornhour does).
    const dir = to > from ? 'right' : 'left'
    scrollBox()?.scrollTo({ top: 0, behavior: 'instant' })
    window.scrollTo({ top: 0, behavior: 'instant' })
    leaving.value = { html, dir }
    flick.value = { dir, to: value }
    clearTimeout(flickTimer)
    flickTimer = setTimeout(endFlick, 1000) // in case the slide's end is never heard (a hidden tab)
  }
  router.replace({ query: { ...route.query, status: value || undefined } })
}

// ── The slide between pills (Popcornhour's library) ──
// While it plays only the first screenful of the new list is drawn, so it stays smooth on a phone; the rest is added
// the moment it ends.
const FLICK_ITEMS = 24
const gridRef = ref(null)
const flick = ref(null) // { dir: 'left' | 'right', to: the pill being opened }
const leaving = ref(null) // { html, dir }: the list being left
let flickTimer = 0

const flicking = computed(() => !!flick.value && flick.value.to === statusFilter.value)
const slideInClass = computed(() => (flicking.value ? `slide-in-${flick.value.dir}` : ''))

function endFlick() {
  clearTimeout(flickTimer)
  flick.value = null
  leaving.value = null
}

/** A copy of the first screenful of the list on screen, as HTML (null when no list is showing). */
function snapshotOf(grid) {
  if (!grid) return null
  const copy = grid.cloneNode(false)
  for (const child of [...grid.children].slice(0, FLICK_ITEMS)) copy.appendChild(child.cloneNode(true))
  copy.querySelectorAll('img').forEach(img => img.setAttribute('loading', 'eager')) // already loaded: show at once
  // Not a second hero cover for the page-opening animation, and nothing in it can be tapped.
  copy.querySelectorAll('[data-hero]').forEach(el => {
    el.removeAttribute('data-hero')
    el.style.viewTransitionName = ''
  })
  copy.querySelectorAll('a').forEach(a => a.removeAttribute('href'))
  return copy.outerHTML
}

// A quick, clearly sideways flick: left for the next pill, right for the previous one (it stops at the ends). Not
// from the pills row itself (it can scroll sideways on a narrow phone), the search box or the sort menu.
let swipe = null

function onTouchStart(e) {
  const t = e.touches[0]
  const ignored = e.target.closest?.('.status-pills, .tb-search, .sort-menu')
  swipe = !selectedCompany.value && e.touches.length === 1 && !ignored ? { x: t.clientX, y: t.clientY, t: Date.now() } : null
}

function onTouchEnd(e) {
  const start = swipe
  swipe = null
  if (!start || flick.value) return // not a one-finger touch, or a slide is still playing
  const t = e.changedTouches[0]
  const dx = t.clientX - start.x
  const dy = t.clientY - start.y
  if (Math.abs(dx) < 50 || Math.abs(dx) < Math.abs(dy) * 2 || Date.now() - start.t > 600) return
  const next = STATUS_FILTERS[STATUS_FILTERS.findIndex(f => f.value === statusFilter.value) + (dx < 0 ? 1 : -1)]
  if (next) setStatusFilter(next.value)
}

function onTouchCancel() {
  swipe = null
}

/** How many of this page's items each pill holds. */
const statusCounts = computed(() => {
  const counts = {}
  for (const f of STATUS_FILTERS) counts[f.value] = platformGames.value.filter(g => matchesStatusFilter(g, f.value)).length
  return counts
})

const statusGames = computed(() => platformGames.value.filter(g => matchesStatusFilter(g, statusFilter.value)))

const statusEmptyText = computed(() => {
  if (statusFilter.value === 'backlog') return 'Every game here has a status. New games start in the Backlog.'
  const label = PLAY_STATUSES.find(s => s.value === statusFilter.value)?.label || ''
  return `No games marked ${label} yet. Pick a status on a game's page.`
})

const query = computed(() => search.value.trim().toLowerCase())

// ── How it plays (?players= one of PLAYER_FILTERS, ?view= one of VIEW_FILTERS; utils/playModes.js) ──
const playersFilter = computed(() => {
  const value = String(route.query.players ?? '')
  return PLAYER_FILTERS.some(f => f.value === value) ? value : ''
})
const viewFilter = computed(() => {
  const value = String(route.query.view ?? '')
  return VIEW_FILTERS.some(f => f.value === value) ? value : ''
})
const playFilterOn = computed(() => !!(playersFilter.value || viewFilter.value))

const playOptions = computed(() => [
  { section: 'Players' },
  ...PLAYER_FILTERS.map(f => ({ value: f.value, label: f.label, icon: f.icon })),
  { section: 'Perspective' },
  ...VIEW_FILTERS.map(f => ({ value: f.value, label: f.label, icon: f.icon })),
  ...(playFilterOn.value
    ? [{ separator: 'clear' }, { value: 'clear', label: 'Clear filter', icon: 'M18 6 6 18M6 6l12 12' }]
    : []),
])

const playFilterLabel = computed(() => {
  const names = [
    PLAYER_FILTERS.find(f => f.value === playersFilter.value)?.label,
    VIEW_FILTERS.find(f => f.value === viewFilter.value)?.label,
  ].filter(Boolean)
  return names.length ? names.join(' · ') : 'Players'
})

/** A pick from the menu: on (in place of its section's other pick), or off when it was already on. */
function pickPlayFilter(value) {
  if (value === 'clear') return clearPlayFilters()
  const key = PLAYER_FILTERS.some(f => f.value === value) ? 'players' : 'view'
  const current = key === 'players' ? playersFilter.value : viewFilter.value
  router.replace({ query: { ...route.query, [key]: current === value ? undefined : value } })
}

function clearPlayFilters() {
  router.replace({ query: { ...route.query, players: undefined, view: undefined } })
}

function playsThatWay(game) {
  const modes = parsePlayModes(game.play_modes)
  if (!modes) return false
  const players = PLAYER_FILTERS.find(f => f.value === playersFilter.value)
  const view = VIEW_FILTERS.find(f => f.value === viewFilter.value)
  return (!players || players.test(modes)) && (!view || view.test(modes))
}

/** This pill's games whose play modes haven't been looked up yet (so can't be filtered). */
const playModesUnknown = computed(() =>
  playFilterOn.value ? statusGames.value.filter(g => isPlayable(g) && parsePlayModes(g.play_modes) == null).length : 0
)

const filteredGames = computed(() => {
  const q = query.value
  let filtered = q ? statusGames.value.filter(g => g.title.toLowerCase().includes(q)) : [...statusGames.value]
  if (playFilterOn.value) filtered = filtered.filter(playsThatWay)
  return filtered.sort((a, b) => compareGames(a, b, activeSort.value.id, sortDir.value))
})

/** The cards drawn: all of them, or just the first screenful while the list slides in. */
const shownGames = computed(() => (flicking.value ? filteredGames.value.slice(0, FLICK_ITEMS) : filteredGames.value))

// ── A company's page: "In my collection" or "All games" (?show=all, so Back returns to the same list) ──
const showingAll = computed(() => !!selectedCompany.value && route.query.show === 'all')

function setScope(scope) {
  router.replace({ query: { ...route.query, show: scope === 'all' ? 'all' : undefined } })
}

const catalogue = ref(null) // { companies, games } from IGDB
const catalogueLoading = ref(false)
const catalogueError = ref('')
let catalogueFor = '' // the company key the catalogue is (being) loaded for

/** Every name to look the company up by on IGDB: its usual name and aliases, and the names it's stored under here. */
function catalogueNames() {
  const names = [...companyAliases(selectedCompany.value), selectedCompany.value]
  for (const g of platformGames.value) {
    for (const n of [g.developer, g.publisher]) if (n && companyKey(n) === companyMatch.value) names.push(n.trim())
  }
  const seen = new Set()
  return names.filter(n => n && !seen.has(n.toLowerCase()) && seen.add(n.toLowerCase()))
}

async function loadCatalogue() {
  // Waits for the collection, as the names the company is stored under come from it.
  if (!showingAll.value || !loaded.value) return
  const key = companyMatch.value
  if (catalogueFor === key && (catalogue.value || catalogueLoading.value)) return
  catalogueFor = key
  catalogue.value = null
  catalogueError.value = ''
  catalogueLoading.value = true
  let res
  try {
    res = await lookupApi.companyGames(catalogueNames())
  } catch {
    res = { ok: false }
  }
  if (catalogueFor !== key) return // another company was opened meanwhile
  const error = res.ok && Array.isArray(res.data?.games) ? res.data.error : res.data?.error || 'failed'
  if (error) {
    catalogueError.value = error === 'igdb_not_configured'
      ? 'Add your IGDB keys in Settings to see everything this company has made.'
      : "IGDB couldn't be reached. Try again later."
  } else {
    catalogue.value = { companies: res.data.companies || [], games: res.data.games }
  }
  catalogueLoading.value = false
}

watch([showingAll, companyMatch, loaded], loadCatalogue, { immediate: true })

const titleKey = (title) => String(title ?? '').toLowerCase().replace(/[^a-z0-9]+/g, '')

function igdbIdOf(item) {
  if (item.igdb_id) return Number(item.igdb_id)
  try {
    return Number(JSON.parse(item.time_to_beat || '{}').igdb_id) || null // the game its times were found for
  } catch {
    return null
  }
}

const EDITION_ENDING = new RegExp(
  "\\s*[-–:]?\\s*(?:(?:game of the year|goty|complete|definitive|deluxe|ultimate|legendary|collector['’]?s|special|" +
    "enhanced|gold|premium|anniversary|standard)\\s+edition|director['’]?s cut)$",
  'i'
)

/** A title without the edition it names: "Tomb Raider: Definitive Edition" → "Tomb Raider", "Star Wars Galactic
 *  Battlegrounds Saga (Jewel Case)" → "Star Wars Galactic Battlegrounds Saga". */
function baseTitle(title) {
  return String(title ?? '').replace(/\s*\([^)]*\)\s*$/, '').replace(EDITION_ENDING, '').trim()
}

/** The IGDB games you have: your item for each IGDB game (or one of its editions), by IGDB id anywhere in the
 *  collection, else by title among this company's items, else by the title without its edition ("Ghost of Tsushima
 *  Director's Cut" → Ghost of Tsushima), for items no game matched exactly. */
const ownedByGame = computed(() => {
  const list = catalogue.value?.games || []
  const byId = new Map()
  for (const g of games.value) {
    const id = igdbIdOf(g)
    if (id && !byId.has(id)) byId.set(id, g.id)
  }
  const byTitle = new Map()
  for (const g of platformGames.value) {
    const key = titleKey(g.title)
    if (key && !byTitle.has(key)) byTitle.set(key, g.id)
  }

  const owned = new Map() // IGDB game id → your item's id
  const used = new Set() // items already matched exactly
  for (const game of list) {
    const editions = game.editions || []
    const ids = [game.igdb_id, ...editions.map(e => e.igdb_id)]
    const titles = [game.title, ...editions.map(e => e.title)]
    const item = ids.map(id => byId.get(id)).find(Boolean) ?? titles.map(t => byTitle.get(titleKey(t))).find(Boolean)
    if (item) {
      owned.set(game.igdb_id, item)
      used.add(item)
    }
  }

  const byBase = new Map()
  for (const g of platformGames.value) {
    const key = titleKey(baseTitle(g.title))
    if (key && !used.has(g.id) && !byBase.has(key)) byBase.set(key, g.id)
  }
  for (const game of list) {
    if (owned.has(game.igdb_id)) continue
    const item = byBase.get(titleKey(game.title))
    if (item) owned.set(game.igdb_id, item)
  }
  return owned
})

/** The company's games, plus the DLC and expansions you have (the rest would bury the games). */
const catalogueGames = computed(() => {
  const owned = ownedByGame.value
  return (catalogue.value?.games || [])
    .map(g => ({ ...g, ownedId: owned.get(g.igdb_id) ?? null }))
    .filter(g => g.kind !== 'addon' || g.ownedId)
})

const catalogueShown = computed(() => {
  const q = query.value
  return q ? catalogueGames.value.filter(g => g.title.toLowerCase().includes(q)) : catalogueGames.value
})

// A big publisher has thousands of games: draw them a batch at a time as the list is scrolled.
const CATALOGUE_BATCH = 120
const catalogueLimit = ref(CATALOGUE_BATCH)
const catalogueDrawn = computed(() => catalogueShown.value.slice(0, catalogueLimit.value))
const moreRef = ref(null)
let moreObserver = null

watch([catalogue, query], () => { catalogueLimit.value = CATALOGUE_BATCH })

watch(moreRef, (el) => {
  moreObserver?.disconnect()
  moreObserver = null
  if (!el || typeof IntersectionObserver === 'undefined') return
  moreObserver = new IntersectionObserver((entries) => {
    if (entries.some(e => e.isIntersecting)) catalogueLimit.value += CATALOGUE_BATCH
  }, { rootMargin: '800px 0px' })
  moreObserver.observe(el)
})

onBeforeUnmount(() => moreObserver?.disconnect())

const ROLE_LABELS = { developer: 'Developer', publisher: 'Publisher' }

/** "2023 · Developer", "2009 · Developer & publisher", "TBA · Publisher", "2021 · Add-on". */
function catalogueLine(g) {
  const year = g.release_date ? g.release_date.slice(0, 4) : 'TBA'
  const roles = g.roles.map(r => ROLE_LABELS[r] || r)
  const role = g.kind === 'addon' ? 'Add-on' : roles.length === 2 ? `${roles[0]} & ${roles[1].toLowerCase()}` : roles[0] || ''
  return [year, role].filter(Boolean).join(' · ')
}

const countLabel = computed(() => {
  if (showingAll.value) {
    const owned = catalogueShown.value.filter(g => g.ownedId).length
    const n = catalogueShown.value.length
    return `${n} ${n === 1 ? 'game' : 'games'} · ${owned} owned`
  }
  if (query.value || playFilterOn.value) return `${filteredGames.value.length} ${filteredGames.value.length === 1 ? 'match' : 'matches'}`
  const n = statusGames.value.length
  if (statusFilter.value) return `${n} ${n === 1 ? 'game' : 'games'}`
  return `${n} ${n === 1 ? 'item' : 'items'}`
})

function typeLabel(type) {
  const labels = {
    game: '🎮 Game',
    console: '🖥️ Console',
    accessory: '🕹️ Accessory',
    figure: '🧸 Figure',
    comic: '📚 Comic',
    funko: '🍿 Funko',
    manga: '📖 Manga',
    misc: '📦 Misc'
  }
  return labels[type] || type
}

function markBroken(id) {
  brokenCoverIds.value[id] = true
}

function coverSrc(game) {
  if (!game) return null
  if (game.cover_url && !brokenCoverIds.value[game.id]) return game.cover_url
  if (needsAutoCover(game.item_type)) return makeFallbackCoverDataUrl(game)
  return null
}

function safeNumber(value) {
  const n = Number(value)
  return Number.isFinite(n) ? n : null
}

function safeDate(value) {
  const ts = new Date(value).getTime()
  return Number.isFinite(ts) ? ts : null
}

function compareText(a, b) {
  return String(a || '').localeCompare(String(b || ''), undefined, { sensitivity: 'base' })
}

/** The saved Main + Extras time in hours, or the main-story time when there is no Extras time; null when neither was found. */
function timeToBeatHours(g) {
  try {
    const raw = g.time_to_beat
    const t = typeof raw === 'object' ? raw : JSON.parse(raw || '{}')
    const h = Number(t?.extra) > 0 ? Number(t.extra) : Number(t?.main)
    return h > 0 ? h : null
  } catch {
    return null
  }
}

function compareGames(a, b, sort, dir) {
  const sign = dir === 'desc' ? -1 : 1
  const byTitle = compareText(a.title, b.title)
  if (sort === 'title') return sign * byTitle
  // Value, release date and time to beat (Main + Extras, else main story): items without one go last whichever way round.
  const sortKey = { value: g => safeNumber(g.current_value), released: g => (g.release_date ? safeDate(g.release_date) : null), beat: timeToBeatHours }[sort]
  if (sortKey) {
    const av = sortKey(a)
    const bv = sortKey(b)
    if (av == null && bv == null) return byTitle
    if (av == null) return 1
    if (bv == null) return -1
    return sign * (av - bv) || byTitle
  }
  if (sort === 'platform') return sign * compareText(a.platform_name, b.platform_name) || byTitle
  // Date added. Items brought in by one import all share the same timestamp, so within it the order they went into
  // the database (their id) is the order they were added; both follow the chosen direction.
  const at = safeDate(a.created_at) ?? 0
  const bt = safeDate(b.created_at) ?? 0
  return sign * (at - bt) || sign * ((safeNumber(a.id) ?? 0) - (safeNumber(b.id) ?? 0)) || byTitle
}

onMounted(() => {
  store.load()
})
</script>

<style scoped>
.back-link {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  margin-bottom: 0.75rem;
  color: var(--text-muted);
  font-size: 0.9rem;
  font-weight: 600;
  text-decoration: none;
  transition: color 0.2s;
}

.back-link:hover {
  color: var(--text);
}

.empty .link-btn {
  display: block;
  margin: 0.75rem auto 0;
  padding: 0;
  border: 0;
  background: none;
  color: var(--primary);
  font: inherit;
  font-weight: 600;
  cursor: pointer;
}

/* Sideways finger movement is left to the flick between pills rather than to the browser. */
.container.swipeable {
  touch-action: pan-y pinch-zoom;
}

/* ── The slide between pills (Popcornhour's). It reaches out to the screen's edges, so the lists slide off them. ── */
.slide-box {
  position: relative;
  overflow-x: clip;
  margin-inline: calc(-1 * var(--container-padding));
  padding-inline: var(--container-padding);
}

.slide-leaving {
  position: absolute;
  top: 0;
  left: var(--container-padding);
  right: var(--container-padding);
  pointer-events: none;
}

@keyframes slide-in-right { from { transform: translateX(100%); } to { transform: none; } }
@keyframes slide-in-left { from { transform: translateX(-100%); } to { transform: none; } }
@keyframes slide-out-left { from { transform: none; } to { transform: translateX(-100%); } }
@keyframes slide-out-right { from { transform: none; } to { transform: translateX(100%); } }

.slide-in-right,
.slide-in-left,
.slide-out-left,
.slide-out-right {
  animation-duration: 0.42s;
  animation-timing-function: cubic-bezier(0.22, 1, 0.36, 1);
  will-change: transform;
  backface-visibility: hidden;
}

.slide-in-right { animation-name: slide-in-right; animation-fill-mode: backwards; }
.slide-in-left { animation-name: slide-in-left; animation-fill-mode: backwards; }
.slide-out-left { animation-name: slide-out-left; animation-fill-mode: forwards; }
.slide-out-right { animation-name: slide-out-right; animation-fill-mode: forwards; }

@media (prefers-reduced-motion: reduce) {
  .slide-in-right,
  .slide-in-left,
  .slide-out-left,
  .slide-out-right {
    animation-duration: 0.01s;
  }
}

/* ── The toolbar's pills (a .tb-group, style.css) ── */
/* Six statuses in one track. On a phone each is just its icon, and the picked one opens up to its name (as the bottom
   bar's tabs do), so they fit without scrolling; the track scrolls sideways only on very narrow screens. */
.status-pills .tb-seg {
  gap: 0;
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

.pill-label {
  display: grid;
  grid-template-columns: 1fr;
}

.pill-label > span {
  overflow: hidden;
  white-space: nowrap;
}

.pill-icon + .pill-label,
.pill-count {
  margin-left: 0.4rem;
}

@media (max-width: 768px) {
  .status-pills .tb-seg {
    padding-inline: 0.6rem;
    transition: color 0.2s ease, background-color 0.2s ease, padding 0.3s cubic-bezier(0.22, 1, 0.36, 1);
  }

  .status-pills .tb-seg.active {
    padding-inline: 0.9rem;
  }

  .pill-count {
    display: none;
  }

  .pill-icon + .pill-label {
    grid-template-columns: 0fr;
    margin-left: 0;
    opacity: 0;
    transition:
      grid-template-columns 0.3s cubic-bezier(0.22, 1, 0.36, 1),
      opacity 0.3s cubic-bezier(0.22, 1, 0.36, 1),
      margin 0.3s cubic-bezier(0.22, 1, 0.36, 1);
  }

  .active .pill-icon + .pill-label {
    grid-template-columns: 1fr;
    margin-left: 0.4rem;
    opacity: 1;
  }
}

@media (prefers-reduced-motion: reduce) {
  .status-pills .tb-seg,
  .pill-icon + .pill-label {
    transition: none;
  }
}

.catalogue-more {
  display: flex;
  justify-content: center;
  margin: 1.5rem 0 0.5rem;
}

.more-btn {
  padding: 0.5rem 1rem;
  border-radius: 9999px;
  border: 1px solid var(--glass-border);
  background: var(--bg-lighter);
  color: var(--text);
  font: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: border-color 0.2s ease;
}

.more-btn:hover {
  border-color: color-mix(in srgb, var(--primary) 50%, transparent);
}

/* Over the poster, top left: this one is in the collection (the card opens it). */
.owned-badge {
  position: absolute;
  top: 0.5rem;
  left: 0.5rem;
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.2rem 0.5rem 0.2rem 0.4rem;
  border-radius: 9999px;
  background: var(--primary);
  color: #fff;
  font-size: 0.7rem;
  font-weight: 700;
  line-height: 1.2;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.45);
  pointer-events: none;
}

.owned-badge svg {
  width: 0.75rem;
  height: 0.75rem;
  stroke-width: 3;
}

/* Games you don't have don't open anything, so they don't lift or shrink as if they would. */
.game-card.not-owned {
  cursor: default;
}

@media (hover: hover) {
  .game-card.not-owned:hover {
    transform: none;
  }
}

.game-card.not-owned:active {
  transform: none;
}

/* ── Toolbar (style.css .tb; on a phone StickyControls sets the bar's own spacing, reaching up under the status bar) ── */
@media (min-width: 769px) {
  .tb {
    margin-top: 1.5rem;
    margin-bottom: 1.25rem;
  }
}

svg {
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
  flex-shrink: 0;
}

.game-card {
  background: var(--bg-light);
  border-radius: 1rem;
  /* Not clipped: the score badge (PosterScore) sits a little above the poster's top edge, like Popcornhour's.
     The cover clips itself instead (below). */
  border: 1px solid var(--glass-border);
  position: relative;
  transition: transform 0.3s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.3s ease, border-color 0.3s ease;
  /* No backdrop blur here: one per card meant hundreds of blurred layers to repaint while scrolling. The glass blur
     stays on a handful of chrome elements (bars, sidebar) so the grid scrolls smoothly on a phone. */
  box-shadow: var(--glass-shadow);
}

/* Only where there is a real pointer: on a phone :hover sticks after a tap, so the card stayed lifted. */
@media (hover: hover) {
  .game-card:hover {
    transform: translateY(-6px);
    box-shadow: 0 16px 40px 0 rgba(0, 0, 0, 0.5);
    border-color: var(--glass-border-hover);
  }
  .game-card:hover .cover-image {
    transform: scale(1.04);
  }
}

.game-card:active {
  transform: scale(0.98);
}

.cover {
  aspect-ratio: 3/4;
  /* The card's rounded top corners, now that the card itself doesn't clip. */
  border-top-left-radius: inherit;
  border-top-right-radius: inherit;
  background: linear-gradient(to bottom, rgba(255, 255, 255, 0.05), rgba(0, 0, 0, 0.4));
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 4rem;
  overflow: hidden;
}

.cover-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 0.5s cubic-bezier(0.22, 1, 0.36, 1);
}

.info {
  padding: 1rem;
}

.info h3 {
  font-size: 1rem;
  margin-bottom: 0.25rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.meta {
  display: flex;
  gap: 0.5rem;
  margin-top: 0.5rem;
  flex-wrap: wrap;
}

.badge {
  background: var(--bg);
  padding: 0.25rem 0.5rem;
  border-radius: 0.25rem;
  font-size: 0.75rem;
  color: var(--text-muted);
}

.value {
  color: var(--success);
  font-weight: bold;
  margin-top: 0.5rem;
}

.card-link {
  position: absolute;
  inset: 0;
}

.type-badge {
  background: var(--primary, #6366f1);
  color: white;
}

/* 3-wide posters on mobile: compact card info */
@media (max-width: 639px) {
  .game-card { border-radius: 0.625rem; }
  .cover { font-size: 2.25rem; }
  .info { padding: 0.4rem 0.5rem 0.5rem; }
  .info h3 { font-size: 0.75rem; margin-bottom: 0.1rem; }
  .info .text-muted {
    font-size: 0.65rem;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .meta { display: none; }
  .value { font-size: 0.75rem; margin-top: 0.2rem; }
  /* "2009 · Developer & publisher" is too long for a third of a phone: let it wrap rather than cut it off. */
  .info .catalogue-line { white-space: normal; }
  .owned-badge { top: 0.3rem; left: 0.3rem; font-size: 0.6rem; padding: 0.15rem 0.4rem 0.15rem 0.3rem; }
  .owned-badge svg { width: 0.6rem; height: 0.6rem; }
}

</style>
