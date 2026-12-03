<template>
  <!-- Popcornhour's Search: one box, then what matches. Here in two parts: your own items (collection and wishlist,
       found as you type) and every game on IGDB, the ones you have marked and opening your item. -->
  <div class="container search-page">
    <h1>Search</h1>
    <p class="text-muted subtitle">Your collection, your wishlist and every game on IGDB</p>

    <StickyControls class="tb">
      <form class="tb-search" role="search" @submit.prevent="done">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="8" /><path d="m21 21-4.3-4.3" /></svg>
        <input
          ref="inputRef"
          v-model="text"
          type="search"
          enterkeyhint="search"
          autocomplete="off"
          autocapitalize="off"
          spellcheck="false"
          placeholder="Try 'Zelda', 'Mario Kart', 'PS2'…"
          aria-label="Search games"
        />
        <button v-if="text" type="button" class="tb-search-clear" aria-label="Clear search" @click="clear">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12" /></svg>
        </button>
      </form>
    </StickyControls>

    <p v-if="!words.length" class="hint text-muted">
      Start typing to search. Words can be a title, a platform or a company, like “mario n64” or “nintendo switch”.
    </p>

    <template v-else>
      <!-- ── Your items: matched here, as you type ── -->
      <section class="section">
        <div class="section-head">
          <h2>In your library</h2>
          <span class="tb-count">{{ libraryCount }}</span>
        </div>
        <div v-if="!loaded" class="loading">Loading your library…</div>
        <p v-else-if="!libraryMatches.length" class="none text-muted">Nothing in your collection or wishlist matches.</p>
        <div v-else class="posters">
          <div
            v-for="item in libraryShown"
            :key="item.id"
            class="poster"
            @click="markHeroPoster($event.currentTarget)"
          >
            <div class="poster-cover" :data-hero="`game:${item.id}`">
              <img
                v-if="coverSrc(item)"
                :src="coverSrc(item)"
                alt=""
                loading="lazy"
                decoding="async"
                @error="broken[item.id] = true"
              />
              <span v-else class="poster-emoji">{{ coverEmoji(item.item_type) }}</span>
              <span v-if="item.is_wishlist" class="poster-badge">
                <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="BOOKMARK" /></svg>
                Wishlist
              </span>
            </div>
            <PosterStatus :item="item" />
            <PosterTime :time-to-beat="item.time_to_beat" />
            <h3 class="poster-title" :title="item.title">{{ item.title }}</h3>
            <p class="poster-line">{{ item.platform_name || typeName(item.item_type) }}</p>
            <router-link :to="`/game/${item.id}`" class="poster-link" :aria-label="item.title" />
          </div>
        </div>
        <button
          v-if="libraryMatches.length > libraryShown.length"
          type="button"
          class="tb-pill more"
          @click="showAllLibrary = true"
        >
          Show all {{ libraryMatches.length }}
        </button>
      </section>

      <!-- ── Every game on IGDB, once the typing settles ── -->
      <section class="section">
        <div class="section-head">
          <h2>All games</h2>
          <span v-if="igdb.games" class="tb-count">{{ igdbCount }}</span>
        </div>
        <div v-if="igdb.loading && !igdb.games" class="loading">Searching IGDB…</div>
        <div v-else-if="igdb.error" class="none">
          <p class="text-muted">{{ igdbError }}</p>
          <router-link v-if="igdb.error === 'igdb_not_configured'" to="/settings/providers" class="btn btn-secondary none-cta">
            Open settings
          </router-link>
        </div>
        <p v-else-if="igdb.games && !igdbGames.length" class="none text-muted">IGDB has no games by that name.</p>
        <div v-else-if="igdb.games" class="posters" :class="{ stale: igdb.loading }">
          <div v-for="g in igdbGames" :key="g.igdb_id" class="poster" @click="markHeroPoster($event.currentTarget)">
            <div class="poster-cover" :data-hero="g.owned ? `game:${g.owned.id}` : `igdb:${g.igdb_id}`">
              <img v-if="g.cover_url" :src="g.cover_url" alt="" loading="lazy" decoding="async" />
              <span v-else class="poster-emoji">🎮</span>
              <span v-if="g.rating" class="poster-rating" :title="`IGDB rating ${g.rating}/100`">{{ g.rating }}</span>
              <span v-if="g.owned" class="poster-badge">
                <svg v-if="g.owned.is_wishlist" viewBox="0 0 24 24" aria-hidden="true"><path :d="BOOKMARK" /></svg>
                <svg v-else viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5" /></svg>
                {{ g.owned.is_wishlist ? 'Wishlist' : 'Owned' }}
              </span>
              <button
                v-else
                type="button"
                class="poster-wish"
                :disabled="isAdding(g)"
                :aria-label="`Add ${g.title} to your wishlist`"
                title="Add to wishlist"
                @click.stop.prevent="addToWishlist(g)"
              >
                <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="BOOKMARK" /></svg>
              </button>
            </div>
            <h3 class="poster-title" :title="g.title">{{ g.title }}</h3>
            <p class="poster-line">{{ igdbLine(g) }}</p>
            <!-- Your item when you have it, else the game's own page (with Add to collection / wishlist). -->
            <router-link
              :to="g.owned ? `/game/${g.owned.id}` : `/igdb/${g.igdb_id}`"
              class="poster-link"
              :aria-label="g.title"
            />
          </div>
        </div>
      </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { searchApi } from '../api'
import StickyControls from '../components/StickyControls.vue'
import PosterStatus from '../components/PosterStatus.vue'
import PosterTime from '../components/PosterTime.vue'
import { useGameStore } from '../stores/useGameStore'
import { useQuickWishlist } from '../composables/useQuickWishlist'
import { coverEmoji, makeFallbackCoverDataUrl, needsAutoCover } from '../utils/coverFallback'
import { ownedFinder } from '../utils/ownedGames'
import { platformInfo } from '../utils/platformCatalog'
import { markHeroPoster } from '../utils/viewTransitions'

// Lucide's bookmark: the Wishlist tab's icon.
const BOOKMARK = 'm19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z'
// Your matches shown before "Show all": two rows on a wide screen, four on a phone.
const LIBRARY_FIRST = 12
const DEBOUNCE_MS = 250

// IGDB's answers by search, kept while the app is open, so Back to a search draws it at once (as Popcornhour's
// query cache does). The server keeps them a few minutes too.
const igdbCache = new Map()

const store = useGameStore()
const { addToWishlist, isAdding } = useQuickWishlist()
const { games, loaded } = storeToRefs(store)
const route = useRoute()
const router = useRouter()

// The search is kept in the address (?q=), so Back from a result returns to it. The Search tab opens a new, empty one.
const kept = () => String(route.query.q ?? '').slice(0, 200)
const text = ref(kept())
const settled = ref(text.value.trim())
const inputRef = ref(null)
const showAllLibrary = ref(false)
const broken = reactive({})

let timer = 0
watch(text, (value) => {
  clearTimeout(timer)
  timer = setTimeout(() => { settled.value = value.trim() }, DEBOUNCE_MS)
})

// Into the address as the typing settles. Replace, not push: typing must not add a Back step per word.
watch(settled, (q) => {
  if (q === kept().trim()) return
  router.replace({ query: { ...route.query, q: q || undefined } })
})

// The address changed by itself (the Search tab tapped while already here, or Back / Forward): follow it.
watch(() => route.query.q, () => {
  const q = kept()
  if (q.trim() === settled.value) return
  clearTimeout(timer)
  text.value = q
  settled.value = q.trim()
  if (!q) inputRef.value?.focus()
})

watch(settled, () => { showAllLibrary.value = false })

function clear() {
  text.value = ''
  settled.value = ''
  inputRef.value?.focus()
}

/** Enter: put the keyboard away on a phone, so the results can be seen. */
function done() {
  clearTimeout(timer)
  settled.value = text.value.trim()
  inputRef.value?.blur()
}

// ── Your items ──
const fold = (value) => String(value ?? '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
const plain = (value) => fold(value).replace(/[^a-z0-9]+/g, ' ').trim()

// Typed straight away, not when it settles: matching your own items is instant.
const words = computed(() => plain(text.value).split(' ').filter(Boolean))

// Each platform's words, with its short name too ("Nintendo 64" is also "n64"), so "mario n64" finds Super Mario 64.
const platformWords = new Map()
function platformText(name) {
  if (!platformWords.has(name)) {
    const slug = platformInfo(name).slug
    platformWords.set(name, `${plain(name)} ${slug && slug !== 'pc' ? slug.replace(/-/g, '') : ''}`)
  }
  return platformWords.get(name)
}

/** Your items where every word typed is in the title, platform, developer or publisher; best first: the title starting
 *  with what was typed, then the title holding it, then all the words in the title, then the rest; A–Z within each. */
const libraryMatches = computed(() => {
  const w = words.value
  if (!w.length) return []
  const phrase = w.join(' ')
  const ranked = []
  for (const item of games.value) {
    const title = plain(item.title)
    const hay = ` ${title} ${platformText(item.platform_name)} ${plain(item.developer)} ${plain(item.publisher)} `
    if (!w.every(word => hay.includes(word))) continue
    const rank = title.startsWith(phrase) ? 0 : title.includes(phrase) ? 1 : w.every(word => title.includes(word)) ? 2 : 3
    ranked.push({ item, rank, title })
  }
  ranked.sort((a, b) => a.rank - b.rank || a.title.localeCompare(b.title))
  return ranked.map(r => r.item)
})

const libraryShown = computed(() =>
  showAllLibrary.value ? libraryMatches.value : libraryMatches.value.slice(0, LIBRARY_FIRST)
)

const libraryCount = computed(() => {
  const n = libraryMatches.value.length
  return loaded.value ? `${n} ${n === 1 ? 'item' : 'items'}` : ''
})

function coverSrc(item) {
  if (item.cover_url && !broken[item.id]) return item.cover_url
  if (needsAutoCover(item.item_type)) return makeFallbackCoverDataUrl(item)
  return null
}

const TYPE_NAMES = {
  game: 'Game', console: 'Console', accessory: 'Accessory', figure: 'Figure', comic: 'Comic', funko: 'Funko', manga: 'Manga',
}
const typeName = (type) => TYPE_NAMES[type] || ''

// ── IGDB ──
const igdb = reactive({ games: null, error: '', loading: false })
let asked = ''

async function searchIgdb(q) {
  asked = q
  if (!q) {
    Object.assign(igdb, { games: null, error: '', loading: false })
    return
  }
  const cached = igdbCache.get(q.toLowerCase())
  if (cached) {
    Object.assign(igdb, { games: cached, error: '', loading: false })
    return
  }
  // The last answer stays (dimmed) while the next is fetched, so the page doesn't jump on every word.
  igdb.loading = true
  let res
  try {
    res = await searchApi.games(q)
  } catch {
    res = { ok: false }
  }
  if (asked !== q) return // more was typed meanwhile
  const error = res.ok ? res.data?.error : res.data?.error || 'failed'
  if (error || !Array.isArray(res.data?.games)) {
    Object.assign(igdb, { games: null, error: error || 'failed', loading: false })
    return
  }
  igdbCache.set(q.toLowerCase(), res.data.games)
  Object.assign(igdb, { games: res.data.games, error: '', loading: false })
}

watch(settled, searchIgdb, { immediate: true })

const owned = computed(() => ownedFinder(games.value))
const igdbGames = computed(() => (igdb.games || []).map(g => ({ ...g, owned: owned.value(g) })))

const igdbCount = computed(() => {
  const n = igdbGames.value.length
  return `${n} ${n === 1 ? 'game' : 'games'}`
})

const igdbError = computed(() => {
  if (igdb.error === 'igdb_not_configured') return 'Add your IGDB keys in Settings to search every game, not just yours.'
  return "IGDB couldn't be reached. Try again in a moment."
})

/** "1998 · N64, GBA" */
function igdbLine(g) {
  const year = g.release_date ? g.release_date.slice(0, 4) : 'TBA'
  return [year, (g.platforms || []).slice(0, 3).join(', ')].filter(Boolean).join(' · ')
}


onMounted(() => {
  store.load()
  // Only a new search puts the cursor in the box: coming Back to results must not pop the keyboard up.
  if (!text.value) inputRef.value?.focus()
})
</script>

<style scoped>
svg {
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
  flex-shrink: 0;
}

.subtitle {
  margin-top: 0.25rem;
  font-size: 0.9rem;
}

.search-page .tb-search {
  max-width: 42rem;
}

.search-page .tb-search input {
  padding-block: 0.8rem;
  font-size: 1rem; /* 16px or more, so a phone doesn't zoom in when the box is tapped */
}

@media (min-width: 769px) {
  .tb {
    margin-top: 1.5rem;
    margin-bottom: 0.5rem;
  }
}

.hint {
  margin-top: 1.25rem;
  font-size: 0.9rem;
  max-width: 42rem;
}

.section {
  margin-top: 1.75rem;
}

.section-head {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
  margin-bottom: 0.9rem;
}

.section-head h2 {
  font-size: 1.25rem;
  font-weight: 600;
  letter-spacing: -0.01em;
}

.none {
  font-size: 0.9rem;
}

.none-cta {
  display: inline-flex;
  margin-top: 0.75rem;
  text-decoration: none;
}

.more {
  margin-top: 1rem;
}

/* ── Posters (as Home's rows, in a grid: 3 across on a phone, as Popcornhour's search) ── */
.posters {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(9.5rem, 1fr));
  gap: 1.5rem 1rem;
  transition: opacity 0.2s ease;
}

/* An older answer, while the newer one is fetched. */
.posters.stale {
  opacity: 0.55;
}

.poster {
  position: relative;
  min-width: 0;
  transition: transform 0.3s cubic-bezier(0.22, 1, 0.36, 1);
}

@media (hover: hover) {
  .poster:hover {
    transform: translateY(-4px);
  }
}

.poster:active {
  transform: scale(0.98);
}

.poster-cover {
  position: relative;
  aspect-ratio: 3 / 4;
  border-radius: 0.75rem;
  overflow: hidden;
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  display: grid;
  place-items: center;
}

.poster-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.poster-emoji {
  font-size: 2.5rem;
}

.poster-rating {
  position: absolute;
  top: 0.4rem;
  right: 0.4rem;
  min-width: 1.9rem;
  padding: 0.15rem 0.35rem;
  border-radius: 0.4rem;
  background: rgba(0, 0, 0, 0.7);
  color: #fff;
  font-size: 0.75rem;
  font-weight: 700;
  text-align: center;
  backdrop-filter: blur(6px);
}

.poster-badge {
  position: absolute;
  top: 0.4rem;
  left: 0.4rem;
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

.poster-badge svg {
  width: 0.75rem;
  height: 0.75rem;
  stroke-width: 3;
}

/* Bottom right of the poster, over the card's own link. */
.poster-wish {
  position: absolute;
  padding: 0;
  cursor: pointer;
  right: 0.4rem;
  bottom: 0.4rem;
  z-index: 2;
  display: grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  border-radius: 9999px;
  border: 1px solid rgba(255, 255, 255, 0.18);
  background: rgba(0, 0, 0, 0.55);
  color: #fff;
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  transition: background-color 0.15s ease;
}

.poster-wish:disabled {
  opacity: 0.6;
  cursor: progress;
}

.poster-wish:hover {
  background: color-mix(in srgb, var(--primary) 70%, black);
}

.poster-wish svg {
  width: 1rem;
  height: 1rem;
}

.poster-title {
  margin-top: 0.5rem;
  font-size: 0.875rem;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.poster-line {
  margin-top: 0.1rem;
  font-size: 0.75rem;
  color: var(--text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.poster-link {
  position: absolute;
  inset: 0;
  z-index: 1;
}

@media (max-width: 768px) {
  .posters {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1.1rem 0.6rem;
  }

  .section-head h2 {
    font-size: 1.1rem;
  }

  .poster-title {
    font-size: 0.8rem;
  }

  .poster-line {
    font-size: 0.7rem;
  }

  .poster-badge {
    top: 0.3rem;
    left: 0.3rem;
    font-size: 0.6rem;
    padding: 0.15rem 0.4rem 0.15rem 0.3rem;
  }

  .poster-badge svg {
    width: 0.6rem;
    height: 0.6rem;
  }

  .poster-rating {
    font-size: 0.65rem;
    min-width: 1.6rem;
  }

  .poster-wish {
    width: 1.75rem;
    height: 1.75rem;
  }
}
</style>
