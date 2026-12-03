<template>
  <div class="container">
    <h1>Play next</h1>
    <p class="lede text-muted">
      Your queue from the Backlog, next up first. Drag a game by its handle to move it up or down.
    </p>

    <div v-if="loading && !queue.length" class="loading">Loading…</div>

    <div v-else-if="!queue.length" class="empty">
      <h3>Nothing queued yet</h3>
      <p class="mb-2">Open a game and pick <strong>Play next</strong> from its Status button.</p>
      <router-link :to="{ path: '/collection', query: { status: 'backlog' } }" class="btn btn-secondary">Browse your Backlog</router-link>
    </div>

    <ol v-else ref="listEl" class="queue" :class="{ sorting: dragId != null }" aria-label="Play next queue">
      <li
        v-for="(game, i) in rows"
        :key="game.id"
        class="row"
        :class="{ dragging: dragId === game.id }"
        :style="dragId === game.id ? { transform: `translateY(${dragOffset}px)` } : null"
        :data-id="game.id"
      >
        <span class="rank" aria-hidden="true">{{ i + 1 }}</span>
        <router-link :to="`/game/${game.id}`" class="row-link" :draggable="false">
          <span class="thumb">
            <img v-if="coverSrc(game)" :src="coverSrc(game)" alt="" loading="lazy" decoding="async" :draggable="false" @error="broken[game.id] = true" />
            <span v-else aria-hidden="true">{{ coverEmoji(game.item_type) }}</span>
          </span>
          <span class="row-text">
            <span class="row-title">{{ game.title }}</span>
            <span class="row-meta text-muted">
              {{ game.platform_name || 'No platform' }}<template v-if="timeOf(game)"> · {{ timeOf(game) }}</template>
            </span>
          </span>
        </router-link>
        <button
          type="button"
          class="icon-btn remove"
          :title="`Take ${game.title} out of Play next`"
          :aria-label="`Take ${game.title} out of Play next`"
          @click="removeFromQueue(game)"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18" /><path d="m6 6 12 12" /></svg>
        </button>
        <button
          type="button"
          class="icon-btn handle"
          :aria-label="`Move ${game.title}, number ${i + 1} of ${rows.length}. Use the up and down arrow keys.`"
          title="Drag to reorder"
          @pointerdown="startDrag($event, game.id)"
          @keydown.up.prevent="moveBy(game.id, -1)"
          @keydown.down.prevent="moveBy(game.id, 1)"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <circle cx="9" cy="6" r="1.4" /><circle cx="15" cy="6" r="1.4" />
            <circle cx="9" cy="12" r="1.4" /><circle cx="15" cy="12" r="1.4" />
            <circle cx="9" cy="18" r="1.4" /><circle cx="15" cy="18" r="1.4" />
          </svg>
        </button>
      </li>
    </ol>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useGameStore } from '../stores/useGameStore'
import { gamesApi, playNextApi } from '../api'
import { playNextQueue } from '../utils/playStatus'
import { coverEmoji, makeFallbackCoverDataUrl, needsAutoCover } from '../utils/coverFallback'
import { notifyError } from '../composables/useNotifications'

const store = useGameStore()
const { games, loading } = storeToRefs(store)

const queue = computed(() => playNextQueue(games.value))

// The game being dragged (its id) and how far it has moved from where it sits in the list.
const listEl = ref(null)
const dragId = ref(null)
const dragOffset = ref(0)

// The order shown: the queue's ids, rearranged as you drag and saved when you let go.
const order = ref([])
watch(queue, (q) => {
  if (dragId.value == null) order.value = q.map(g => g.id)
}, { immediate: true })

const byId = computed(() => Object.fromEntries(queue.value.map(g => [g.id, g])))
const rows = computed(() => order.value.map(id => byId.value[id]).filter(Boolean))

// ── Covers and times ─────────────────────────────────────────────────────────

const broken = ref({})

function coverSrc(game) {
  if (game.cover_url && !broken.value[game.id]) return game.cover_url
  if (needsAutoCover(game.item_type)) return makeFallbackCoverDataUrl(game)
  return null
}

/** "12h" under an hour as "45m", to the nearest half hour; the main story, else main + extras. */
function timeOf(game) {
  let t = game.time_to_beat
  if (typeof t === 'string') {
    try { t = JSON.parse(t) } catch { t = null }
  }
  const h = Number(t?.main) || Number(t?.extra)
  if (!(h > 0)) return ''
  if (h < 1) return `${Math.max(Math.round(h * 60), 1)}m to beat`
  const halves = Math.round(h * 2) / 2
  return `${Math.floor(halves)}${halves % 1 ? '½' : ''}h to beat`
}

// ── Reordering ───────────────────────────────────────────────────────────────
// Pointer events, so it works with a finger as well as a mouse: the row follows the pointer, and swaps with its
// neighbour once it has moved past half of it.

let startY = 0
let before = []

function rowEl(id) {
  return listEl.value?.querySelector(`[data-id="${id}"]`)
}

function startDrag(e, id) {
  if (e.button !== 0) return
  e.preventDefault()
  e.currentTarget.setPointerCapture?.(e.pointerId)
  before = [...order.value]
  dragId.value = id
  dragOffset.value = 0
  startY = e.clientY
  window.addEventListener('pointermove', onMove)
  window.addEventListener('pointerup', endDrag)
  window.addEventListener('pointercancel', endDrag)
}

function onMove(e) {
  if (dragId.value == null) return
  const gap = 8 // the list's row gap
  // A quick flick can pass several rows in one move: swap past each of them.
  for (;;) {
    dragOffset.value = e.clientY - startY
    const i = order.value.indexOf(dragId.value)
    const next = rowEl(order.value[i + 1])
    const prev = rowEl(order.value[i - 1])
    if (next && dragOffset.value > (next.offsetHeight + gap) / 2) {
      swap(i, i + 1)
      startY += next.offsetHeight + gap
    } else if (prev && dragOffset.value < -(prev.offsetHeight + gap) / 2) {
      swap(i, i - 1)
      startY -= prev.offsetHeight + gap
    } else {
      break
    }
  }
}

function swap(a, b) {
  const next = [...order.value]
  ;[next[a], next[b]] = [next[b], next[a]]
  order.value = next
}

function endDrag() {
  window.removeEventListener('pointermove', onMove)
  window.removeEventListener('pointerup', endDrag)
  window.removeEventListener('pointercancel', endDrag)
  if (dragId.value == null) return
  dragId.value = null
  dragOffset.value = 0
  if (order.value.join() !== before.join()) save(before)
}

/** From the keyboard: up or down one place, keeping focus on the handle. */
async function moveBy(id, step) {
  const i = order.value.indexOf(id)
  const j = i + step
  if (i < 0 || j < 0 || j >= order.value.length) return
  const prior = [...order.value]
  swap(i, j)
  save(prior)
  await nextTick()
  rowEl(id)?.querySelector('.handle')?.focus()
}

async function save(prior) {
  const ids = [...order.value]
  // Shown straight away; put back if the server says no.
  ids.forEach((id, i) => store.updateGame({ id, play_next: i + 1 }))
  try {
    const res = await playNextApi.reorder(ids)
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
  } catch (e) {
    console.error('Failed to save the Play next order:', e)
    notifyError('Failed to save the new order.')
    prior.forEach((id, i) => store.updateGame({ id, play_next: i + 1 }))
    order.value = prior
  }
}

async function removeFromQueue(game) {
  const place = game.play_next
  store.updateGame({ id: game.id, play_next: null })
  try {
    const res = await gamesApi.update(game.id, { play_next: false })
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
  } catch (e) {
    console.error('Failed to take it out of Play next:', e)
    notifyError('Failed to update Play next.')
    store.updateGame({ id: game.id, play_next: place })
  }
}

onMounted(() => store.load())
onBeforeUnmount(endDrag)
</script>

<style scoped>
.lede {
  margin: 0.25rem 0 1.5rem;
}

.queue {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 8px; /* onMove's gap */
  max-width: 760px;
}

.row {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.5rem 0.5rem 0.5rem 0.75rem;
  background: var(--bg-light);
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  position: relative;
}

.row.dragging {
  z-index: 2;
  background: var(--bg-lighter);
  border-color: var(--primary);
  box-shadow: var(--glass-shadow);
}

/* While dragging, nothing on the page is picked up as text. */
.queue.sorting {
  user-select: none;
  -webkit-user-select: none;
}

.rank {
  width: 1.5rem;
  flex-shrink: 0;
  text-align: center;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  color: var(--text-muted);
}

.row:first-child .rank {
  color: var(--primary);
}

.row-link {
  display: flex;
  align-items: center;
  gap: 0.875rem;
  flex: 1;
  min-width: 0;
  color: inherit;
  text-decoration: none;
}

.thumb {
  width: 48px;
  aspect-ratio: 3 / 4;
  flex-shrink: 0;
  border-radius: 0.375rem;
  overflow: hidden;
  background: var(--bg);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.5rem;
}

.thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.row-text {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  min-width: 0;
}

.row-title {
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-meta {
  font-size: 0.85rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.icon-btn {
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: none;
  border: 0;
  border-radius: 0.5rem;
  color: var(--text-muted);
  cursor: pointer;
}

.icon-btn svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
}

.icon-btn:hover,
.icon-btn:focus-visible {
  color: var(--text);
  background: var(--bg-lighter);
}

.remove svg {
  width: 16px;
  height: 16px;
}

.handle {
  cursor: grab;
  /* The finger drags the row instead of scrolling the page. */
  touch-action: none;
}

.handle svg {
  fill: currentColor;
  stroke: none;
}

.dragging .handle {
  cursor: grabbing;
  color: var(--primary);
}
</style>
