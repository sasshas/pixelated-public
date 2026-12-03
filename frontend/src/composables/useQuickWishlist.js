/** One tap onto the wishlist: the game's details come from IGDB, no form. (Adding to the collection still opens the
 *  add form, for your copy's platform, condition and price.) */

import { reactive } from 'vue'
import { gamesApi, lookupApi } from '../api'
import { useGameStore } from '../stores/useGameStore'
import { chipsFor } from '../utils/platformMatch'
import { notifyError, notifySuccess } from './useNotifications'

/** IGDB ids being added right now, so their buttons can show it and not add twice. */
const adding = reactive(new Set())

export function useQuickWishlist() {
  const store = useGameStore()

  const isAdding = (g) => adding.has(Number(g?.igdb_id))

  /** g: an IGDB game ({ igdb_id, title, cover_url, … }). Returns the new item's id, or null. */
  async function addToWishlist(g) {
    const igdbId = Number(g?.igdb_id)
    if (!igdbId || adding.has(igdbId)) return null
    adding.add(igdbId)
    try {
      await store.load()
      const res = await lookupApi.igdbGame(igdbId)
      const r = (res.ok && res.data?.result) || {}
      // The platform only when the game is on just one of yours; otherwise it's left for when you buy it.
      const chips = chipsFor({ source: 'igdb', ...g, ...r }, store.platforms)
      const payload = {
        title: r.title || g.title,
        item_type: 'game',
        is_wishlist: true,
        quantity: 1,
        igdb_id: igdbId,
        platform_id: chips.length === 1 ? chips[0].platformId : null,
        cover_url: r.cover_url || g.cover_url || null,
        genre: r.genre || null,
        description: r.description || null,
        release_date: r.release_date || null,
        developer: r.developer || null,
        publisher: r.publisher || null,
      }
      if (!payload.title) {
        notifyError('Could not find that game on IGDB.')
        return null
      }
      const saved = await gamesApi.create(payload)
      if (saved.status === 409) {
        notifyError('That game is already in your items.')
        return null
      }
      if (!saved.ok) {
        const detail = saved.data?.detail
        notifyError(detail?.message || detail || 'Failed to add to your wishlist.')
        return null
      }
      notifySuccess(`${payload.title} added to your wishlist.`)
      await store.refresh()
      return saved.data?.id ?? null
    } catch (e) {
      console.error('Quick wishlist add failed:', e)
      notifyError('Failed to add to your wishlist.')
      return null
    } finally {
      adding.delete(igdbId)
    }
  }

  return { addToWishlist, isAdding }
}
