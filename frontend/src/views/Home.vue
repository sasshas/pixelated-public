<template>
  <div class="home">
    <!-- Popcornhour's Home: the top trending game large across the top, then rows of posters. -->
    <section v-if="hero" class="hero">
      <img v-if="hero.backdrop_url" :src="hero.backdrop_url" alt="" class="hero-art" />
      <img v-else :src="hero.cover_url" alt="" class="hero-art blurred" />
      <div class="hero-fade" aria-hidden="true"></div>
      <div class="hero-body">
        <p class="hero-kicker">
          {{ rails[0].title }}<span v-if="yearOf(hero)" class="hero-year"> · {{ yearOf(hero) }}</span>
        </p>
        <h1 class="hero-title">
          <router-link :to="hero.owned ? `/game/${hero.owned.id}` : `/igdb/${hero.igdb_id}`">{{ hero.title }}</router-link>
        </h1>
        <p v-if="hero.summary" class="hero-summary">{{ hero.summary }}</p>
        <div class="hero-buttons">
          <router-link v-if="hero.owned" :to="`/game/${hero.owned.id}`" class="hero-btn primary">
            {{ hero.owned.is_wishlist ? 'On your wishlist' : 'In your collection' }}
          </router-link>
          <template v-else>
            <router-link :to="addLink(hero)" class="hero-btn primary">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14" /><path d="M12 5v14" /></svg>
              Add to collection
            </router-link>
            <button type="button" class="hero-btn" :disabled="isAdding(hero)" @click="addToWishlist(hero)">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="BOOKMARK" /></svg>
              {{ isAdding(hero) ? 'Adding…' : 'Wishlist' }}
            </button>
          </template>
        </div>
      </div>
    </section>

    <div class="rails" :class="{ 'no-hero': !hero }">
      <h1 v-if="!hero" class="page-title">Home</h1>

      <div v-if="loading" class="loading">Loading trending games…</div>
      <div v-else-if="error" class="empty">
        <h3>Couldn't load trending games</h3>
        <p>{{ error }}</p>
        <router-link v-if="needsKeys" to="/settings/providers" class="btn btn-secondary empty-cta">Open settings</router-link>
      </div>

      <section v-for="rail in rails" :key="rail.key" class="rail">
        <h2 class="rail-title">{{ rail.title }}</h2>
        <div class="rail-row" :data-rail="rail.key">
          <div v-for="g in rail.games" :key="g.igdb_id" class="poster" @click="markHeroPoster($event.currentTarget)">
            <div class="poster-cover" :data-hero="g.owned ? `game:${g.owned.id}` : `igdb:${g.igdb_id}`">
              <img :src="g.cover_url" alt="" loading="lazy" decoding="async" />
              <button
                v-if="!g.owned"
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
            <!-- Beside the cover, not inside it, so they poke a little above its top edge (Popcornhour's poster
                 badges) instead of being clipped, and aren't carried along when the cover grows into the game's page. -->
            <PosterScore :scores="g.owned?.scores" :igdb="g.rating" />
            <PosterOwned :owned="g.owned" />
            <PosterTime :time-to-beat="g.owned?.time_to_beat" />
            <h3 class="poster-title" :title="g.title">{{ g.title }}</h3>
            <p class="poster-line">{{ posterLine(g, rail.key) }}</p>
            <!-- The whole card: your item when you have it, else the game's own page (with Add to collection /
                 wishlist). -->
            <router-link
              :to="g.owned ? `/game/${g.owned.id}` : `/igdb/${g.igdb_id}`"
              class="poster-link"
              :aria-label="g.title"
            />
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script>
// Kept between visits, so coming back to Home (Back from a game's page) draws the rows at once, at their full height,
// and the router can put the page back where it was scrolled, instead of at the top of a "Loading" page. They are still
// fetched afresh on each visit, in the background.
let cachedTrending = null
// How far each row was scrolled sideways, for each history entry (vue-router numbers them in history.state.position).
const railScroll = new Map()
</script>

<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { onBeforeRouteLeave } from 'vue-router'
import { trendingApi } from '../api'
import { useGameStore } from '../stores/useGameStore'
import { useQuickWishlist } from '../composables/useQuickWishlist'
import { ownedFinder } from '../utils/ownedGames'
import { markHeroPoster } from '../utils/viewTransitions'
import PosterScore from '../components/PosterScore.vue'
import PosterOwned from '../components/PosterOwned.vue'
import PosterTime from '../components/PosterTime.vue'

// Lucide's bookmark: the Wishlist tab's icon.
const BOOKMARK = 'm19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z'

const store = useGameStore()
const { addToWishlist, isAdding } = useQuickWishlist()
const { games } = storeToRefs(store)

const data = ref(cachedTrending)
const loading = ref(!cachedTrending)
const errorCode = ref(cachedTrending?.error || '')

const historyEntry = () => window.history.state?.position

const railRows = () => document.querySelectorAll('.home .rail-row[data-rail]')

// Leaving Home: note how far each row is scrolled sideways, against this page's history entry (still the current one
// here, before the next page's is pushed).
onBeforeRouteLeave(() => {
  const entry = historyEntry()
  if (typeof entry !== 'number') return
  const saved = {}
  for (const el of railRows()) saved[el.dataset.rail] = el.scrollLeft
  railScroll.set(entry, saved)
})

/** Back to this page: each row scrolled sideways to where it was. */
function restoreRailScroll() {
  const saved = railScroll.get(historyEntry())
  if (!saved) return
  for (const el of railRows()) {
    const left = saved[el.dataset.rail]
    if (left) el.scrollLeft = left
  }
}

/** Your items (collection or wishlist), so a trending game you have is marked and opens it. */
const owned = computed(() => ownedFinder(games.value))

const rails = computed(() =>
  (data.value?.rails || []).map(rail => ({
    ...rail,
    games: rail.games.map(g => ({ ...g, owned: owned.value(g) }))
  }))
)

const hero = computed(() => rails.value[0]?.games[0] || null)

const needsKeys = computed(() => errorCode.value === 'igdb_not_configured')
const error = computed(() => {
  if (!errorCode.value) return ''
  if (needsKeys.value) return 'Add your IGDB keys in Settings to see what is trending.'
  if (errorCode.value === 'nothing_found') return 'IGDB has nothing to show right now. Try again later.'
  return "IGDB couldn't be reached. Try again later."
})

function yearOf(g) {
  return g.release_date ? g.release_date.slice(0, 4) : ''
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** Under each poster: the release date for the newest and upcoming rows (when it comes out matters there), else the
 *  year; then the platforms. */
function posterLine(g, railKey) {
  let when = yearOf(g) || 'TBA'
  if ((railKey === 'upcoming' || railKey === 'new') && g.release_date) {
    const [y, m, d] = g.release_date.split('-').map(Number)
    when = `${d} ${MONTHS[m - 1]} ${y}`
  }
  const platforms = g.platforms.slice(0, 3).join(', ')
  return [when, platforms].filter(Boolean).join(' · ')
}

/** The add form with this game looked up. */
function addLink(g) {
  return { path: '/add', query: { title: g.title, igdb_id: g.igdb_id || undefined } }
}

onMounted(async () => {
  store.load()
  restoreRailScroll()
  try {
    const res = await trendingApi.get()
    if (res.ok && Array.isArray(res.data?.rails)) {
      const first = !data.value
      data.value = cachedTrending = res.data
      errorCode.value = res.data.error || ''
      if (first) nextTick(restoreRailScroll)
    } else if (!data.value) {
      // A refresh that fails keeps the rows already shown.
      errorCode.value = res.data?.error || 'failed'
    }
  } catch {
    if (!data.value) errorCode.value = 'failed'
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.home {
  padding-bottom: 2rem;
}

svg {
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
  flex-shrink: 0;
}

/* ── Hero ── */
.hero {
  position: relative;
  height: 58vh;
  min-height: 420px;
  max-height: 640px;
  overflow: hidden;
  display: flex;
  align-items: flex-end;
}

.hero-art {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.hero-art.blurred {
  filter: blur(28px) saturate(1.2);
  transform: scale(1.15);
}

/* Fades into the page at the bottom and darkens the left, behind the words. */
.hero-fade {
  position: absolute;
  inset: 0;
  background:
    linear-gradient(to top, var(--bg) 0%, color-mix(in srgb, var(--bg) 70%, transparent) 45%, color-mix(in srgb, var(--bg) 10%, transparent) 100%),
    linear-gradient(to right, color-mix(in srgb, var(--bg) 80%, transparent), color-mix(in srgb, var(--bg) 30%, transparent) 50%, transparent);
}

.hero-body {
  position: relative;
  max-width: 42rem;
  padding: 0 2.5rem 3.5rem;
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}

.hero-kicker {
  font-size: 0.75rem;
  font-weight: 700;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  color: var(--primary);
}

.hero-year {
  color: var(--text-muted);
}

.hero-title {
  font-size: clamp(2.25rem, 5vw, 3.75rem);
  font-weight: 700;
  letter-spacing: -0.02em;
  line-height: 1.05;
  text-wrap: balance;
}

/* The title opens the game's page. */
.hero-title a {
  color: inherit;
  text-decoration: none;
  text-underline-offset: 0.12em;
  text-decoration-thickness: 2px;
}

.hero-title a:hover {
  text-decoration: underline;
}

.hero-summary {
  color: var(--text-muted);
  font-size: 0.95rem;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.hero-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding-top: 0.35rem;
}

.hero-btn {
  cursor: pointer;
  font-family: inherit;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.65rem 1.25rem;
  border-radius: 9999px;
  border: 1px solid var(--glass-border-hover);
  background: var(--bg-lighter);
  color: var(--text);
  font-size: 0.875rem;
  font-weight: 600;
  text-decoration: none;
  transition: filter 0.15s ease, border-color 0.15s ease;
}

.hero-btn:disabled {
  opacity: 0.6;
  cursor: progress;
}

.hero-btn.primary {
  background: var(--primary);
  border-color: transparent;
  color: #fff;
}

.hero-btn:hover {
  filter: brightness(1.08);
}

.hero-btn svg {
  width: 1rem;
  height: 1rem;
}

/* ── Rows of posters ── */
.rails {
  padding: 0 2.5rem;
  display: flex;
  flex-direction: column;
  gap: 2.75rem;
}

.rails.no-hero {
  padding-top: 2rem;
}

.page-title {
  margin-bottom: -1rem;
}

.rail-title {
  font-size: 1.25rem;
  font-weight: 600;
  letter-spacing: -0.01em;
  margin-bottom: 0.75rem;
}

.rail-row {
  display: flex;
  gap: 1rem;
  overflow-x: auto;
  scrollbar-width: none;
  margin: 0 -2.5rem;
  /* Room above for the cards' lift on hover and the badges poking above the posters. */
  padding: 0.75rem 2.5rem 0.25rem;
  margin-top: -0.75rem;
  scroll-padding-inline: 2.5rem;
}

.rail-row::-webkit-scrollbar {
  display: none;
}

.poster {
  position: relative;
  flex: 0 0 10rem;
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
}

.poster-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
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
  transition: background-color 0.15s ease, color 0.15s ease;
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

.empty-cta {
  margin-top: 0.75rem;
}

@media (max-width: 768px) {
  /* The picture starts at the very top of the screen, under the status bar. */
  .hero {
    margin-top: calc(-1 * env(safe-area-inset-top));
  }

  .hero-body {
    padding: 0 1rem 1rem;
  }

  .hero-summary {
    font-size: 0.875rem;
  }

  .rails {
    padding: 0 1rem;
    gap: 2.25rem;
    margin-top: 1.25rem;
  }

  .rails.no-hero {
    padding-top: 1.25rem;
    margin-top: 0;
  }

  .rail-title {
    font-size: 1.1rem;
  }

  .rail-row {
    gap: 0.75rem;
    margin: -0.75rem -1rem 0;
    padding: 0.75rem 1rem 0.25rem;
    scroll-padding-inline: 1rem;
  }

  .poster {
    flex-basis: 7.25rem;
  }
  .poster-title {
    font-size: 0.8rem;
  }

  .poster-line {
    font-size: 0.7rem;
  }
}
</style>
