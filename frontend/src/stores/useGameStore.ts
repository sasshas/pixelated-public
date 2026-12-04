import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { gamesApi, platformsApi } from '../api'
import type { Game, Platform } from '../types'

export const useGameStore = defineStore('games', () => {
  // ── State ──────────────────────────────────────────────────
  const games = ref<Game[]>([])
  const platforms = ref<Platform[]>([])
  const loading = ref<boolean>(false)
  const loaded = ref<boolean>(false)
  const error = ref<unknown>(null)

  // ── Getters ────────────────────────────────────────────────
  const collection = computed<Game[]>(() => games.value.filter(g => !g.is_wishlist))
  const wishlist = computed<Game[]>(() => games.value.filter(g => !!g.is_wishlist))

  const platformMap = computed<Record<number, Platform>>(() => {
    const map: Record<number, Platform> = {}
    for (const p of platforms.value) map[p.id] = p
    return map
  })

  // ── Actions ────────────────────────────────────────────────

  // When the list was last fetched. A tab left open (on the desktop, say) must still see what was added elsewhere (from
  // the phone): before, it fetched once per page load, showed an empty collection, and then the add form said the item
  // it had just been told wasn't there was "already in your collection".
  let fetchedAt = 0
  const STALE_MS = 30_000
  let inFlight: Promise<void> | null = null

  /** Load all data. Cached data shows straight away; if it is over 30 s old it is fetched again behind it. */
  function load(force = false): Promise<void> {
    // A forced refresh (just after a save) must not settle for a fetch that started before the save.
    if (inFlight && !force) return inFlight
    if (loaded.value && !force && Date.now() - fetchedAt < STALE_MS) return Promise.resolve()
    const run: Promise<void> = (inFlight || Promise.resolve())
      .then(() => fetchAll(!loaded.value))
      .finally(() => { if (inFlight === run) inFlight = null })
    inFlight = run
    return run
  }

  async function fetchAll(showLoading: boolean): Promise<void> {
    if (showLoading) loading.value = true
    error.value = null
    try {
      const [gRes, pRes] = await Promise.all([
        gamesApi.list(),
        platformsApi.list()
      ])
      // A failed fetch keeps what is shown rather than blanking it.
      if (gRes.ok) games.value = Array.isArray(gRes.data) ? (gRes.data as Game[]) : []
      if (pRes.ok) platforms.value = Array.isArray(pRes.data) ? (pRes.data as Platform[]) : []
      if (gRes.ok && pRes.ok) {
        loaded.value = true
        fetchedAt = Date.now()
      } else {
        // Pages say so rather than showing an empty collection that isn't.
        error.value = new Error(`Couldn't load the collection (HTTP ${gRes.ok ? pRes.status : gRes.status})`)
      }
    } catch (e: unknown) {
      error.value = e
      console.error('[GameStore] Failed to load data:', e)
    } finally {
      loading.value = false
    }
  }

  // Coming back to the tab: pick up changes made elsewhere in the meantime.
  if (typeof document !== 'undefined') {
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible' && loaded.value) load()
    })
  }

  /** Force a full refresh from the server (after add / delete / edit). */
  function refresh(): Promise<void> {
    return load(true)
  }

  /** Optimistically update a single game in the cache after an edit. */
  function updateGame(updatedGame: Partial<Game> & { id: number }): void {
    const idx = games.value.findIndex(g => g.id === updatedGame.id)
    if (idx !== -1) {
      games.value[idx] = { ...games.value[idx], ...updatedGame }
    }
  }

  /** Remove a single game from the cache after deletion. */
  function removeGame(id: number): void {
    games.value = games.value.filter(g => g.id !== id)
  }

  /** Add a newly created game to the cache. */
  function addGame(game: Game): void {
    games.value.push(game)
  }

  return {
    // state
    games, platforms, loading, loaded, error,
    // getters
    collection, wishlist, platformMap,
    // actions
    load, refresh, updateGame, removeGame, addGame
  }
})
