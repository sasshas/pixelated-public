<template>
  <!-- A game's page for one not in the collection, opened from Search or Home: the item page's look (artwork, poster,
       title, times, overview), all from IGDB, with Add to collection and Add to wishlist where Wishlist and Status are
       on an item's page. -->
  <div class="container">
    <div v-if="loading && !game" class="loading">Loading…</div>

    <div v-else-if="!game" class="empty">
      <h3>{{ errorTitle }}</h3>
      <p class="mb-2">{{ errorText }}</p>
      <router-link v-if="error === 'igdb_not_configured'" to="/settings/providers" class="btn btn-secondary">Open settings</router-link>
      <button v-else type="button" class="btn btn-secondary" @click="goBack">Back</button>
    </div>

    <div v-else class="detail-page">
      <header class="hero" :class="{ 'has-art': !!backdropSrc }">
        <div class="hero-backdrop" aria-hidden="true">
          <img v-if="backdropSrc" :key="backdropSrc" :src="backdropSrc" alt="" class="hero-art" @error="backdropFailed = true" />
          <img v-else-if="coverSrc" :src="coverSrc" alt="" class="hero-blur" />
          <div class="hero-fade"></div>
        </div>
        <div class="hero-corner">
          <button v-if="game.trailer_key" type="button" class="float-glass trailer-btn trailer-btn-wide" @click="openOverlay('trailer')">
            <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path :d="PLAY" /></svg>
            Watch trailer
          </button>
        </div>

        <div class="hero-content">
          <div class="hero-poster">
            <!-- The poster tapped on Search or Home grows into this one (utils/viewTransitions.js). -->
            <div class="cover-large hero-target" :style="coverSrc ? undefined : HERO_STYLE">
              <img
                v-if="coverSrc"
                :src="coverSrc"
                :alt="`Cover of ${game.title}`"
                class="cover-image"
                :style="HERO_STYLE"
                @error="coverFailed = true"
              />
              <span v-else class="cover-emoji" aria-hidden="true">🎮</span>
            </div>
          </div>

          <div class="hero-info">
            <div class="hero-heading">
              <div class="hero-title-wrap">
                <button v-if="game.trailer_key" type="button" class="float-glass trailer-btn trailer-btn-phone" @click="openOverlay('trailer')">
                  <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path :d="PLAY" /></svg>
                  Watch trailer
                </button>
                <h1 class="hero-title">{{ game.title }}</h1>
              </div>
              <div v-if="game.age_rating || releasedLabel || playtimeLabel" class="hero-icons">
                <img v-if="ageRatingMark" :src="ageRatingMark" :alt="ageRatingLabel" :title="ageRatingLabel" class="age-rating-mark" />
                <span v-else-if="game.age_rating" class="age-rating-text" :title="ageRatingLabel">{{ game.age_rating }}</span>
                <span v-if="releasedLabel" class="hero-icon-item">
                  <svg class="hero-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M8 2v4" /><path d="M16 2v4" /><rect width="18" height="18" x="3" y="4" rx="2" /><path d="M3 10h18" />
                  </svg>
                  <span class="sr-only">Released </span>{{ releasedLabel }}
                </span>
                <span v-if="playtimeLabel" class="hero-icon-item" :title="playtimeTitle">
                  <svg class="hero-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <circle cx="12" cy="12" r="10" /><path d="M12 6v6l4 2" />
                  </svg>
                  <span class="sr-only">Time to beat </span>{{ playtimeLabel }}
                </span>
              </div>
              <p v-if="makers.length" class="hero-byline">
                by <template v-for="(name, i) in makers" :key="name"><span v-if="i">, </span>{{ name }}</template>
              </p>
              <!-- Phones: beside the poster, in place of the byline. -->
              <dl v-if="headingFacts.length" class="hero-meta">
                <div v-for="row in headingFacts" :key="row.label" class="hero-meta-row">
                  <dt :class="{ 'sr-only': row.bare }">{{ row.label }}</dt>
                  <dd>{{ row.value }}</dd>
                </div>
              </dl>
            </div>

            <div v-if="game.genres.length" class="genre-pills">
              <span v-for="name in game.genres" :key="name" class="genre-pill">{{ name }}</span>
            </div>

            <div v-if="game.rating" class="score-bar">
              <component
                :is="game.igdb_url ? 'a' : 'span'"
                class="score-pill"
                :href="game.igdb_url || undefined"
                :target="game.igdb_url ? '_blank' : undefined"
                :rel="game.igdb_url ? 'noopener' : undefined"
                :title="ratingTitle"
              >
                <span class="score-badge score-badge-igdb">IGDB</span>
                <span class="score-value">{{ game.rating }}<span class="score-suffix">/100</span></span>
              </component>
            </div>

            <!-- In the place of an item's Wishlist and Status buttons. Once added (or found among your items by its
                 IGDB id or title), the one button opens your item instead. -->
            <div v-if="owned" class="track-bar single">
              <router-link :to="`/game/${owned.id}`" class="track-btn on">
                <svg v-if="owned.is_wishlist" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path :d="BOOKMARK" /></svg>
                <svg v-else viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M20 6 9 17l-5-5" /></svg>
                {{ owned.is_wishlist ? 'On your wishlist' : 'In your collection' }}
              </router-link>
            </div>
            <div v-else class="track-bar">
              <router-link :to="addLink(game)" class="track-btn primary">
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14" /><path d="M12 5v14" /></svg>
                Add to collection
              </router-link>
              <button type="button" class="track-btn" :disabled="isAdding(game)" @click="addToWishlist(game)">
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path :d="BOOKMARK" /></svg>
                {{ isAdding(game) ? 'Adding…' : 'Add to wishlist' }}
              </button>
            </div>

            <div v-if="timeToBeatRows.length" class="ttb">
              <h2 class="hero-overview-title">How long to beat</h2>
              <dl class="ttb-list">
                <div v-for="row in timeToBeatRows" :key="row.key" class="ttb-item" :title="row.title">
                  <dt>{{ row.label }}</dt>
                  <dd>{{ row.value }}</dd>
                </div>
              </dl>
              <p class="ttb-source">
                {{ timeToBeatSource }} ·
                <a :href="hltbUrl" target="_blank" rel="noopener">Compare on HowLongToBeat ↗</a>
              </p>
            </div>

            <!-- How it plays, from IGDB (every platform's multiplayer details together). -->
            <div v-if="playChips.length" class="plays">
              <h2 class="hero-overview-title">How it plays</h2>
              <PlayModeChips :modes="game.play_modes" :genres="game.genres" />
              <p class="ttb-source">From IGDB, across its platforms</p>
            </div>

            <div v-if="game.summary" class="hero-overview">
              <h2 class="hero-overview-title">Overview</h2>
              <p class="description-text" :class="{ clamped: !summaryOpen && clampable(game.summary) }">{{ game.summary }}</p>
              <button v-if="clampable(game.summary)" type="button" class="link-btn" @click="summaryOpen = !summaryOpen">
                {{ summaryOpen ? 'Show less' : 'Read more' }}
              </button>
            </div>

            <div v-if="game.storyline" class="hero-overview">
              <h2 class="hero-overview-title">Story</h2>
              <p class="description-text" :class="{ clamped: !storyOpen && clampable(game.storyline) }">{{ game.storyline }}</p>
              <button v-if="clampable(game.storyline)" type="button" class="link-btn" @click="storyOpen = !storyOpen">
                {{ storyOpen ? 'Show less' : 'Read more' }}
              </button>
            </div>

            <dl v-if="factRows.length" class="hero-facts">
              <div v-for="row in factRows" :key="row.label" class="hero-fact" :class="{ 'desktop-only': row.desktopOnly }">
                <dt>{{ row.label }}</dt>
                <dd>
                  <span v-for="tag in row.tags" :key="tag" class="fact-tag" :class="{ strong: row.strong }">{{ tag }}</span>
                </dd>
              </div>
            </dl>
          </div>
        </div>
      </header>

      <!-- Screenshots: a row to scroll through; tap one to see it large. -->
      <section v-if="game.screenshots.length" class="strip-section">
        <h2 class="hero-overview-title">Screenshots</h2>
        <div class="shot-row">
          <button
            v-for="(shot, i) in game.screenshots"
            :key="shot.full"
            type="button"
            class="shot"
            :aria-label="`Screenshot ${i + 1}`"
            @click="openOverlay('shot', i)"
          >
            <img :src="shot.thumb" alt="" loading="lazy" decoding="async" />
          </button>
        </div>
      </section>

      <!-- Similar games, as IGDB lists them: each opens its own page, or your item when you have it. -->
      <section v-if="similar.length" class="strip-section">
        <h2 class="hero-overview-title">More like this</h2>
        <div class="poster-row">
          <div v-for="g in similar" :key="g.igdb_id" class="poster" @click="markHeroPoster($event.currentTarget)">
            <div class="poster-cover" :data-hero="g.owned ? `game:${g.owned.id}` : `igdb:${g.igdb_id}`">
              <img v-if="g.cover_url" :src="g.cover_url" alt="" loading="lazy" decoding="async" />
              <span v-else class="poster-emoji">🎮</span>
            </div>
            <PosterScore :scores="g.owned?.scores" />
            <PosterOwned :owned="g.owned" />
            <PosterTime :time-to-beat="g.owned?.time_to_beat" />
            <h3 class="poster-title" :title="g.title">{{ g.title }}</h3>
            <p class="poster-line">{{ g.release_date ? g.release_date.slice(0, 4) : 'TBA' }}</p>
            <router-link :to="g.owned ? `/game/${g.owned.id}` : `/igdb/${g.igdb_id}`" class="poster-link" :aria-label="g.title" />
          </div>
        </div>
      </section>

      <Teleport to="body">
        <!-- Phones: a round Back button floating over the artwork, top left, as on an item's page. -->
        <button type="button" class="float-glass float-back" aria-label="Back" title="Back" @click="goBack">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M19 12H5" />
            <path d="m12 19-7-7 7-7" />
          </svg>
        </button>

        <!-- The trailer or a screenshot, over the page. Open while the address says so (?trailer=1, ?shot=2), so the
             phone's Back closes it rather than leaving the page. -->
        <div v-if="overlay" class="overlay" role="dialog" :aria-label="overlay.kind === 'trailer' ? 'Trailer' : 'Screenshot'" @click="closeOverlay">
          <button type="button" class="overlay-close" aria-label="Close" title="Close" @click.stop="closeOverlay">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true">
              <path d="M18 6 6 18" />
              <path d="m6 6 12 12" />
            </svg>
          </button>
          <div v-if="overlay.kind === 'trailer'" class="trailer-frame" @click.stop>
            <iframe
              :src="`https://www.youtube-nocookie.com/embed/${encodeURIComponent(game.trailer_key)}?autoplay=1&rel=0`"
              title="Trailer"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowfullscreen
            ></iframe>
          </div>
          <template v-else>
            <img :src="overlay.shot.full" alt="" class="overlay-shot" @click.stop />
            <template v-if="game.screenshots.length > 1">
              <button type="button" class="overlay-nav prev" aria-label="Previous screenshot" @click.stop="stepShot(-1)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg>
              </button>
              <button type="button" class="overlay-nav next" aria-label="Next screenshot" @click.stop="stepShot(1)">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg>
              </button>
              <p class="overlay-count">{{ overlay.index + 1 }} / {{ game.screenshots.length }}</p>
            </template>
          </template>
        </div>
      </Teleport>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { igdbGamesApi } from '../api'
import { useGameStore } from '../stores/useGameStore'
import { useQuickWishlist } from '../composables/useQuickWishlist'
import { ownedFinder } from '../utils/ownedGames'
import { HERO_POSTER, markHeroPoster } from '../utils/viewTransitions'
import { playModeChips } from '../utils/playModes'
import PlayModeChips from '../components/PlayModeChips.vue'
import PosterScore from '../components/PosterScore.vue'
import PosterOwned from '../components/PosterOwned.vue'
import PosterTime from '../components/PosterTime.vue'
import markG from '../assets/classification/au-g.png'
import markPG from '../assets/classification/au-pg.png'
import markM from '../assets/classification/au-m.png'
import markMA15 from '../assets/classification/au-ma15.png'
import markR18 from '../assets/classification/au-r18.png'
import markX18 from '../assets/classification/au-x18.png'
import markCTC from '../assets/classification/au-ctc.png'

const props = defineProps({ igdbId: { type: String, required: true } })

// Lucide's bookmark (the Wishlist tab's icon) and a play triangle.
const BOOKMARK = 'm19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z'
const PLAY = 'M8 5.14v13.72a1 1 0 0 0 1.52.85l10.9-6.86a1 1 0 0 0 0-1.7L9.52 4.29A1 1 0 0 0 8 5.14Z'
const HERO_STYLE = { viewTransitionName: HERO_POSTER }
const CLASSIFICATION_MARKS = { G: markG, PG: markPG, M: markM, 'MA15+': markMA15, 'R18+': markR18, 'X18+': markX18, CTC: markCTC }
// Longer than this and the text starts folded to a few lines, with Read more.
const CLAMP_CHARS = 420

// Pages already seen, kept while the app is open, so Back to one (or a similar game's page and back) draws at once.
const pageCache = new Map()

const route = useRoute()
const router = useRouter()
const store = useGameStore()
const { addToWishlist, isAdding } = useQuickWishlist()
const { games } = storeToRefs(store)

const game = ref(null)
const error = ref('')
const loading = ref(true)
const backdropFailed = ref(false)
const coverFailed = ref(false)
const summaryOpen = ref(false)
const storyOpen = ref(false)

async function load(id) {
  backdropFailed.value = false
  coverFailed.value = false
  summaryOpen.value = false
  storyOpen.value = false
  error.value = ''
  const cached = pageCache.get(id)
  if (cached) {
    game.value = cached
    loading.value = false
    return
  }
  game.value = null
  loading.value = true
  let res
  try {
    res = await igdbGamesApi.get(id)
  } catch {
    res = { ok: false }
  }
  if (id !== props.igdbId) return // moved on to another game meanwhile
  const found = res.ok ? res.data?.game : null
  if (found) {
    pageCache.set(id, found)
    game.value = found
  } else {
    error.value = (res.ok ? res.data?.error : res.data?.error) || 'failed'
  }
  loading.value = false
}

watch(() => props.igdbId, (id) => load(id), { immediate: true })

const errorTitle = computed(() => (error.value === 'not_found' ? 'Game not found' : "Couldn't load this game"))
const errorText = computed(() => {
  if (error.value === 'igdb_not_configured') return 'Add your IGDB keys in Settings to see games that are not in your collection.'
  if (error.value === 'not_found') return 'IGDB has no game with this id.'
  return "IGDB couldn't be reached. Try again in a moment."
})

/** Your item for this game (collection or wishlist), by IGDB id or title, or null. */
const findOwned = computed(() => ownedFinder(games.value))
const owned = computed(() => (game.value ? findOwned.value(game.value) : null))
const similar = computed(() => (game.value?.similar || []).map(g => ({ ...g, owned: findOwned.value(g) })))

const coverSrc = computed(() => (coverFailed.value ? null : game.value?.cover_url || null))
const backdropSrc = computed(() => (backdropFailed.value ? null : game.value?.backdrop_url || null))

const makers = computed(() => {
  const g = game.value || {}
  return [...new Set([g.developer, g.publisher].map(v => String(v || '').trim()).filter(Boolean))]
})

/** "16 Aug 2013" */
const releasedLabel = computed(() => {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(game.value?.release_date || ''))
  if (!m) return ''
  return new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'
  })
})

const platformNames = computed(() => (game.value?.platforms || []).map(p => p.name))

/** Beside the poster on a phone: the platforms (no visible label), developer and publisher. */
const headingFacts = computed(() => {
  const g = game.value || {}
  const abbrs = (g.platforms || []).map(p => p.abbr)
  return [
    { label: 'Platforms', value: abbrs.slice(0, 4).join(', ') + (abbrs.length > 4 ? ` +${abbrs.length - 4}` : ''), bare: true },
    { label: 'Developed by', value: g.developer },
    { label: 'Published by', value: g.publisher }
  ]
    .map(row => ({ ...row, value: String(row.value || '').trim() }))
    .filter(row => row.value)
})

/** Labelled rows under the overview. Developer and publisher are beside the poster on a phone already. */
const factRows = computed(() => {
  const g = game.value || {}
  return [
    { label: 'Platforms', tags: platformNames.value, strong: true },
    { label: 'Themes', tags: g.themes || [] },
    // Shown as How it plays' chips, when there are any.
    { label: 'Modes', tags: playChips.value.length ? [] : g.modes || [] },
    { label: 'Developer', tags: g.developer ? [g.developer] : [], desktopOnly: true },
    { label: 'Publisher', tags: g.publisher ? [g.publisher] : [], desktopOnly: true }
  ].filter(row => row.tags.length)
})

const ratingTitle = computed(() => {
  const count = game.value?.rating_count
  return `IGDB rating${count ? `, from ${Number(count).toLocaleString()} ratings` : ''}${game.value?.igdb_url ? ' · open on IGDB' : ''}`
})

const ageRatingMark = computed(() => CLASSIFICATION_MARKS[game.value?.age_rating] || '')
const ageRatingLabel = computed(() => `Australian Classification: ${game.value?.age_rating}`)

// ── How long to beat (as on an item's page) ──

/** "45 min" under an hour, else to the nearest half hour: "12 h", "12½ h". */
function formatHours(hours) {
  const h = Number(hours)
  if (!(h > 0)) return ''
  if (h < 1) return `${Math.max(Math.round(h * 60), 1)} min`
  const halves = Math.round(h * 2) / 2
  return `${Math.floor(halves)}${halves % 1 ? '½' : ''} h`
}

const timeToBeat = computed(() => game.value?.time_to_beat || {})

const playChips = computed(() => playModeChips(game.value?.play_modes, game.value?.genres || []))

const timeToBeatRows = computed(() => {
  const t = timeToBeat.value
  return [
    { key: 'main', label: 'Main story', title: 'To the credits, without spending notable time on extras' },
    { key: 'extra', label: 'Main + extras', title: 'Mixing in some extras such as side quests' },
    { key: 'complete', label: 'Completionist', title: 'To 100% completion' }
  ]
    .filter(row => t[row.key] > 0)
    .map(row => ({ ...row, value: formatHours(t[row.key]) }))
})

/** Under the title: main + extras, else the main story, as "42h 6m". */
const playtimeLabel = computed(() => {
  const minutes = Math.round(Number(timeToBeat.value.extra || timeToBeat.value.main || 0) * 60)
  if (!(minutes > 0)) return ''
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  return h ? `${h}h${m ? ` ${m}m` : ''}` : `${m}m`
})

const playtimeTitle = computed(() =>
  `How long to beat: ${timeToBeat.value.extra ? 'main story + extras' : 'main story'}, from IGDB players' times`
)

const timeToBeatSource = computed(() => {
  const count = timeToBeat.value.count
  return count ? `Average of ${Number(count).toLocaleString()} IGDB players' times` : "From IGDB players' times"
})

const hltbUrl = computed(() => `https://howlongtobeat.com/?q=${encodeURIComponent(game.value?.title || '')}`)

const clampable = (text) => String(text || '').length > CLAMP_CHARS

/** The add form with this game looked up. */
function addLink(g) {
  return { path: '/add', query: { title: g.title, igdb_id: g.igdb_id } }
}

// ── Back, trailer and screenshots ──

const canGoBack = () => !!window.history.state?.back

/** Back to where you came from; opened straight from a link, to Search. */
function goBack() {
  if (canGoBack()) router.back()
  else router.push('/search')
}

/** The trailer (?trailer=1) or a screenshot (?shot=N) over the page, or null. */
const overlay = computed(() => {
  const g = game.value
  if (!g) return null
  if (route.query.trailer === '1' && g.trailer_key) return { kind: 'trailer' }
  const index = Number(route.query.shot)
  if (route.query.shot != null && Number.isInteger(index) && g.screenshots[index]) {
    return { kind: 'shot', index, shot: g.screenshots[index] }
  }
  return null
})

/** Opening adds a history entry, so the phone's Back closes it. */
function openOverlay(kind, index = 0) {
  router.push({ query: { ...route.query, ...(kind === 'trailer' ? { trailer: '1' } : { shot: String(index) }) } })
}

function closeOverlay() {
  const { trailer, shot, ...query } = route.query
  // Back undoes the entry opening it added; a page opened with it already open has nothing to go back to.
  if (canGoBack()) router.back()
  else router.replace({ query })
}

/** The next or previous screenshot, in place (not another Back step each). */
function stepShot(step) {
  const n = game.value.screenshots.length
  const next = (overlay.value.index + step + n) % n
  router.replace({ query: { ...route.query, shot: String(next) } })
}

function onKey(e) {
  if (!overlay.value) return
  if (e.key === 'Escape') closeOverlay()
  else if (overlay.value.kind === 'shot' && e.key === 'ArrowRight') stepShot(1)
  else if (overlay.value.kind === 'shot' && e.key === 'ArrowLeft') stepShot(-1)
}

// The page behind an open trailer or screenshot doesn't scroll.
watch(() => !!overlay.value, (open) => { document.body.style.overflow = open ? 'hidden' : '' })

onMounted(() => {
  store.load()
  window.addEventListener('keydown', onKey)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
  document.body.style.overflow = ''
})
</script>

<style scoped>
/* The look of an item's page (GameDetail.vue): the same hero, poster, title row, buttons, times and facts. */
.detail-page {
  display: flex;
  flex-direction: column;
  gap: 2rem;
}

.hero {
  position: relative;
  margin: calc(-1 * var(--container-padding)) calc(-1 * var(--container-padding)) 0;
}

.hero-backdrop {
  position: relative;
  height: clamp(170px, 22vw, 280px);
  overflow: hidden;
  background:
    radial-gradient(circle at 15% 20%, color-mix(in srgb, var(--primary) 40%, transparent), transparent 55%),
    radial-gradient(circle at 85% 90%, color-mix(in srgb, var(--secondary) 30%, transparent), transparent 55%),
    #111114;
}

.hero.has-art .hero-backdrop {
  height: clamp(240px, 42vw, 520px);
}

.hero-art {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 30%;
  animation: fade-in 0.5s ease both;
}

@keyframes fade-in {
  from {
    opacity: 0;
  }
}

.hero-blur {
  position: absolute;
  inset: -15%;
  width: 130%;
  height: 130%;
  object-fit: cover;
  filter: blur(32px) saturate(1.4);
  opacity: 0.8;
}

.hero-fade {
  position: absolute;
  inset: 0;
  background: linear-gradient(to top, var(--bg) 0%, color-mix(in srgb, var(--bg) 55%, transparent) 35%, transparent 75%);
}

.hero-content {
  position: relative;
  display: grid;
  grid-template-columns: 224px minmax(0, 1fr);
  gap: 2rem;
  padding: 0 var(--container-padding);
  margin-top: -6rem;
  align-items: start;
}

.hero.has-art .hero-content {
  margin-top: -8rem;
}

.hero-poster {
  position: relative;
  min-width: 0;
}

.cover-large {
  aspect-ratio: 3/4;
  background: linear-gradient(to bottom, rgba(255, 255, 255, 0.05), rgba(0, 0, 0, 0.4));
  border-radius: 0.75rem;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  box-shadow: 0 18px 45px rgba(0, 0, 0, 0.6);
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.cover-emoji {
  font-size: 6rem;
}

.cover-image {
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
  object-fit: contain;
  display: block;
}

.hero-info {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  min-width: 0;
  padding-top: 3rem;
}

.hero-title-wrap {
  position: relative;
}

.hero-title {
  font-size: clamp(1.6rem, 1rem + 2.4vw, 3rem);
  font-weight: 800;
  line-height: 1.08;
  letter-spacing: -0.025em;
  overflow-wrap: anywhere;
  text-shadow: 0 2px 18px rgba(0, 0, 0, 0.6);
}

.hero-byline {
  margin-top: 0.35rem;
  font-size: 1rem;
  color: rgba(248, 250, 252, 0.7);
  text-shadow: 0 1px 10px rgba(0, 0, 0, 0.6);
}

.hero-meta {
  display: none;
}

.hero-icons {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.375rem 0.75rem;
  margin-top: 0.75rem;
  font-size: 0.875rem;
  line-height: 1.25rem;
  color: var(--text-muted);
  text-shadow: 0 1px 10px rgba(0, 0, 0, 0.6);
}

.hero-icon-item {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  font-variant-numeric: tabular-nums;
}

.hero-icon {
  width: 1rem;
  height: 1rem;
  flex-shrink: 0;
}

.age-rating-mark {
  width: 2.5rem;
  height: 2.5rem;
  flex-shrink: 0;
}

.age-rating-text {
  display: inline-flex;
  align-items: center;
  border-radius: 0.375rem;
  padding: 0.125rem 0.5rem;
  background: #3f3f46;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.025em;
  text-shadow: none;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

.genre-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.genre-pill {
  font-size: 0.75rem;
  line-height: 1rem;
  padding: 0.25rem 0.75rem;
  border-radius: 999px;
  color: var(--text);
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
}

.score-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  font-size: 0.875rem;
}

.score-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.75rem;
  border-radius: 0.75rem;
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
  text-decoration: none;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}

a.score-pill:hover {
  border-color: var(--glass-border-hover);
  background: rgba(63, 63, 70, 0.7);
}

.score-badge {
  font-size: 10px;
  font-weight: 700;
  line-height: 1.4;
  padding: 0.125rem 0.375rem;
  border-radius: 0.25rem;
  letter-spacing: 0.02em;
}

.score-badge-igdb {
  color: #fff;
  background: #9147ff;
}

.score-value {
  font-weight: 600;
  color: var(--text);
  font-variant-numeric: tabular-nums;
}

.score-suffix {
  font-weight: 500;
  color: var(--text-muted);
}

/* Add to collection and Add to wishlist: an item page's two big round buttons, the first filled in. */
.track-bar {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
  max-width: 28rem;
}

.track-bar.single {
  grid-template-columns: 1fr;
  max-width: 13.6rem;
}

.track-btn {
  cursor: pointer;
  font-family: inherit;
  height: 48px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  border-radius: 999px;
  border: 1px solid var(--glass-border-hover);
  background: var(--bg-lighter);
  color: var(--text);
  font-size: 0.875rem;
  font-weight: 600;
  text-decoration: none;
  transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease, transform 0.15s ease;
  -webkit-tap-highlight-color: transparent;
}

.track-btn:disabled {
  opacity: 0.6;
  cursor: progress;
}

.track-btn:hover {
  border-color: color-mix(in srgb, var(--primary) 50%, transparent);
}

.track-btn:active {
  transform: scale(0.97);
}

.track-btn.primary {
  background: var(--primary);
  border-color: var(--primary);
  color: #fff;
}

.track-btn.primary:hover {
  background: color-mix(in srgb, var(--primary) 85%, white);
}

.track-btn.on {
  background: color-mix(in srgb, var(--primary) 20%, transparent);
  border-color: color-mix(in srgb, var(--primary) 50%, transparent);
  color: var(--primary);
}

.track-btn svg {
  width: 1rem;
  height: 1rem;
  flex-shrink: 0;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.ttb-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 0;
}

.ttb-item {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
  min-width: 7.5rem;
  padding: 0.5rem 0.85rem;
  border-radius: 0.75rem;
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
}

.ttb-item dt {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.ttb-item dd {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--text);
}

.ttb-source {
  margin: 0.5rem 0 0;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.ttb-source a {
  color: inherit;
  text-decoration: underline;
  text-underline-offset: 2px;
}

.ttb-source a:hover {
  color: var(--text);
}

.plays {
  max-width: 56rem;
}

.hero-overview {
  max-width: 56rem;
}

.hero-overview-title {
  font-size: 1.125rem;
  line-height: 1.75rem;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 0.5rem;
}

.description-text {
  font-size: 1rem;
  line-height: 1.625;
  color: var(--text-muted);
  white-space: pre-line;
}

.description-text.clamped {
  display: -webkit-box;
  -webkit-line-clamp: 5;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.link-btn {
  margin-top: 0.35rem;
  padding: 0;
  border: 0;
  background: none;
  color: var(--primary);
  font: inherit;
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
}

.hero-facts {
  max-width: 75ch;
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  padding-top: 1rem;
  border-top: 1px solid var(--glass-border);
}

.hero-fact {
  display: grid;
  grid-template-columns: 7.5rem minmax(0, 1fr);
  align-items: baseline;
  gap: 1rem;
}

.hero-fact dt {
  font-size: 0.75rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-muted);
}

.hero-fact dd {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem 0.9rem;
}

.fact-tag {
  font-size: 0.9rem;
  font-weight: 500;
  padding-bottom: 1px;
  border-bottom: 1px solid rgba(248, 250, 252, 0.35);
}

.fact-tag.strong {
  border: 1px solid rgba(248, 250, 252, 0.3);
  border-radius: 0.4rem;
  padding: 0.05rem 0.55rem;
}

/* ── Screenshots and similar games: rows that scroll sideways ── */
.shot-row,
.poster-row {
  display: flex;
  gap: 0.75rem;
  overflow-x: auto;
  scroll-snap-type: x proximity;
  /* Snap the first picture in line with the heading, not to the edge of the screen. */
  scroll-padding-inline: var(--container-padding);
  scrollbar-width: none;
  margin: 0 calc(-1 * var(--container-padding));
  padding: 0.25rem var(--container-padding) 0.75rem;
}

.shot-row::-webkit-scrollbar,
.poster-row::-webkit-scrollbar {
  display: none;
}

/* Room above the posters for their badges, which poke a little above the top edge, and their lift on hover. */
.poster-row {
  padding-top: 0.75rem;
  margin-top: -0.5rem;
}

.shot {
  flex: 0 0 auto;
  width: clamp(16rem, 30vw, 22rem);
  aspect-ratio: 16 / 9;
  padding: 0;
  border-radius: 0.75rem;
  overflow: hidden;
  border: 1px solid var(--glass-border);
  background: var(--bg-lighter);
  cursor: zoom-in;
  scroll-snap-align: start;
}

.shot img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 0.3s ease;
}

@media (hover: hover) {
  .shot:hover img {
    transform: scale(1.04);
  }

  .poster:hover {
    transform: translateY(-4px);
  }
}

.poster {
  position: relative;
  flex: 0 0 auto;
  width: 9.5rem;
  scroll-snap-align: start;
  transition: transform 0.3s cubic-bezier(0.22, 1, 0.36, 1);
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
}

.poster-link {
  position: absolute;
  inset: 0;
  z-index: 1;
}

/* ── Buttons floating over the artwork ── */
.float-glass {
  color: #fff;
  background: rgba(0, 0, 0, 0.45);
  border: 1px solid rgba(255, 255, 255, 0.15);
  -webkit-backdrop-filter: blur(12px);
  backdrop-filter: blur(12px);
  cursor: pointer;
  transition: transform 0.15s ease, background-color 0.15s ease;
}

.float-glass:active {
  transform: scale(0.95);
}

.float-back {
  display: none;
  position: fixed;
  top: max(0.75rem, env(safe-area-inset-top));
  left: 0.75rem;
  z-index: 90;
  width: 2.5rem;
  height: 2.5rem;
  border-radius: 999px;
  align-items: center;
  justify-content: center;
}

.float-back svg {
  width: 1.25rem;
  height: 1.25rem;
}

.hero-corner {
  position: absolute;
  top: 1rem;
  right: var(--container-padding);
  z-index: 4;
  display: flex;
  gap: 0.5rem;
}

.trailer-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.625rem 1.25rem;
  border-radius: 999px;
  font-size: 0.875rem;
  font-weight: 600;
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.35);
}

.trailer-btn svg {
  width: 1rem;
  height: 1rem;
}

@media (hover: hover) {
  .float-glass:hover {
    background-color: rgba(0, 0, 0, 0.65);
  }
}

.trailer-btn-phone {
  display: none;
}

/* ── The trailer or a screenshot over a dimmed page ── */
.overlay {
  position: fixed;
  inset: 0;
  z-index: 300;
  display: grid;
  place-items: center;
  padding: 1rem;
  background: rgba(0, 0, 0, 0.88);
  -webkit-backdrop-filter: blur(4px);
  backdrop-filter: blur(4px);
  animation: fade-in 0.2s ease both;
}

.overlay-close,
.overlay-nav {
  position: absolute;
  width: 2.5rem;
  height: 2.5rem;
  display: grid;
  place-items: center;
  border-radius: 999px;
  color: var(--text);
  background: rgba(39, 39, 42, 0.9);
  border: 1px solid var(--glass-border-hover);
  cursor: pointer;
  z-index: 1;
}

.overlay-close {
  top: max(1rem, env(safe-area-inset-top));
  right: 1rem;
}

.overlay-nav {
  top: 50%;
  transform: translateY(-50%);
}

.overlay-nav.prev {
  left: 1rem;
}

.overlay-nav.next {
  right: 1rem;
}

.overlay-close svg,
.overlay-nav svg {
  width: 1.25rem;
  height: 1.25rem;
}

.overlay-count {
  position: absolute;
  bottom: max(1rem, env(safe-area-inset-bottom));
  left: 50%;
  transform: translateX(-50%);
  font-size: 0.85rem;
  color: rgba(255, 255, 255, 0.75);
  font-variant-numeric: tabular-nums;
}

.overlay-shot {
  max-width: 100%;
  max-height: 85vh;
  border-radius: 0.75rem;
  box-shadow: 0 25px 50px rgba(0, 0, 0, 0.6);
}

.trailer-frame {
  width: 100%;
  max-width: 64rem;
  aspect-ratio: 16 / 9;
  border-radius: 1rem;
  overflow: hidden;
  background: #000;
  box-shadow: 0 25px 50px rgba(0, 0, 0, 0.6), 0 0 0 1px var(--glass-border);
}

.trailer-frame iframe {
  display: block;
  width: 100%;
  height: 100%;
  border: 0;
}

@media (max-width: 1100px) {
  .hero-content {
    grid-template-columns: 180px minmax(0, 1fr);
  }
}

@media (max-width: 768px) {
  .hero {
    margin-top: calc(-1 * var(--container-padding) - env(safe-area-inset-top));
  }

  .hero-backdrop {
    height: calc(clamp(170px, 22vw, 280px) + env(safe-area-inset-top));
  }

  .hero.has-art .hero-backdrop {
    height: calc(clamp(240px, 42vw, 520px) + env(safe-area-inset-top));
  }

  .float-back {
    display: flex;
  }

  .hero-corner {
    top: max(0.75rem, env(safe-area-inset-top));
  }
}

@media (max-width: 639px) {
  .trailer-btn-wide {
    display: none;
  }

  .trailer-btn-phone {
    display: inline-flex;
    position: absolute;
    right: 0;
    bottom: 100%;
    margin-bottom: 25px;
    z-index: 2;
    padding: 0.5rem 1rem;
    font-size: 0.8rem;
  }

  .hero {
    margin: calc(-1rem - env(safe-area-inset-top)) -1rem 0;
  }

  .hero.has-art .hero-backdrop {
    height: calc(62vw + env(safe-area-inset-top));
  }

  .hero-backdrop {
    height: calc(150px + env(safe-area-inset-top));
  }

  /* Small poster beside the title; everything else full width below. */
  .hero-content,
  .hero.has-art .hero-content {
    grid-template-columns: 112px minmax(0, 1fr);
    gap: 1rem;
    padding: 0 1rem;
    margin-top: -4rem;
  }

  .hero-info {
    display: contents;
  }

  .hero-poster { grid-column: 1; grid-row: 1; }
  .hero-heading { grid-column: 2; grid-row: 1; align-self: center; }
  .genre-pills,
  .score-bar,
  .track-bar,
  .ttb,
  .plays,
  .hero-overview,
  .hero-facts { grid-column: 1 / -1; }

  .track-bar,
  .track-bar.single { max-width: none; }

  /* The three times share one row; one or two keep a third each rather than stretching across it. */
  .ttb-item { flex: 1 1 0; min-width: 0; max-width: calc((100% - 1rem) / 3); padding: 0.45rem 0.6rem; }

  .hero-title { font-size: 1.35rem; }

  .hero-icons { margin-top: 0.5rem; font-size: 0.75rem; line-height: 1rem; }
  .hero-icon { width: 0.875rem; height: 0.875rem; }
  .age-rating-mark { width: 2rem; height: 2rem; }

  .hero-byline,
  .hero-fact.desktop-only {
    display: none;
  }

  .hero-meta {
    display: flex;
    flex-direction: column;
    gap: 0.3rem;
    margin-top: 0.6rem;
  }

  .hero-meta-row {
    display: block;
    line-height: 1.25;
  }

  .hero-meta dt {
    display: inline;
    margin-right: 0.3em;
    font-size: 0.62rem;
    font-weight: 500;
    letter-spacing: 0.08em;
    color: var(--text-muted);
  }

  .hero-meta dd {
    display: inline;
    margin: 0;
    font-size: 0.85rem;
    font-weight: 500;
    line-height: 1.25;
    overflow-wrap: anywhere;
    text-shadow: 0 1px 10px rgba(0, 0, 0, 0.6);
  }

  .hero-fact { grid-template-columns: 5.5rem minmax(0, 1fr); gap: 0.75rem; }

  .cover-emoji {
    font-size: 3rem;
  }

  /* The page's side padding is 1rem here. */
  .shot-row,
  .poster-row {
    margin: 0 -1rem;
    padding-inline: 1rem;
  }

  .shot {
    width: 78vw;
  }

  .poster {
    width: 7rem;
  }

  .poster-title {
    font-size: 0.8rem;
  }

  .overlay-nav {
    top: auto;
    bottom: max(0.75rem, env(safe-area-inset-bottom));
    transform: none;
  }
}
</style>
