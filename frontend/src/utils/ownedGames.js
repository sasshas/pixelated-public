/** Matching games from IGDB (Home's rows, Search) to your own items, so one you already have is marked and opens it. */

/** A title with only its letters and digits, lower case: "The Legend of Zelda: BotW" and "legend of zelda botw" meet. */
export const titleKey = (title) => String(title ?? '').toLowerCase().replace(/[^a-z0-9]+/g, '')

/** The IGDB id an item was matched to: its own, or that of the game its play times were found for. */
export function igdbIdOf(item) {
  if (item.igdb_id) return Number(item.igdb_id)
  try {
    return Number(JSON.parse(item.time_to_beat || '{}').igdb_id) || null
  } catch {
    return null
  }
}

/** A finder for your items (collection or wishlist): by IGDB id, else by title among your games. owned(g) gives your
 *  item for IGDB game g, or null. */
export function ownedFinder(items) {
  const byId = new Map()
  const byTitle = new Map()
  for (const g of items) {
    const id = igdbIdOf(g)
    if (id && !byId.has(id)) byId.set(id, g)
    if ((!g.item_type || g.item_type === 'game') && !byTitle.has(titleKey(g.title))) byTitle.set(titleKey(g.title), g)
  }
  return (g) => byId.get(g.igdb_id) || byTitle.get(titleKey(g.title)) || null
}
