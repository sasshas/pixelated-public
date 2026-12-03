/**
 * Where you are with a game, as picked from the Status button on its page (as a show's status on Popcornhour).
 * Stored on the item as `play_status`; no status means it is still in the Backlog.
 *
 * Each icon is Lucide's (play, check, pause, ban) as one or more stroked paths.
 */
export const PLAY_STATUSES = [
  { value: 'playing', label: 'Playing', icon: ['M6 3l14 9-14 9z'] },
  { value: 'completed', label: 'Completed', icon: ['M20 6 9 17l-5-5'] },
  { value: 'paused', label: 'Paused', icon: ['M14 4h4v16h-4z', 'M6 4h4v16H6z'] },
  { value: 'dropped', label: 'Dropped', icon: ['M12 2a10 10 0 1 0 0 20 10 10 0 1 0 0-20z', 'm4.9 4.9 14.2 14.2'] },
]

/** Lucide's inbox: the Backlog pill's icon. */
const BACKLOG_ICON = [
  'M22 12h-6l-2 3h-4l-2-3H2',
  'M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z',
]

/**
 * The collection's filter pills, in order: everything, then the games with no status yet, then each status.
 * On a phone a pill with an icon shows just that, and opens up to its name when picked; All is always the word.
 */
export const STATUS_FILTERS = [
  { value: '', label: 'All', icon: null },
  { value: 'backlog', label: 'Backlog', icon: BACKLOG_ICON },
  ...PLAY_STATUSES.map(({ value, label, icon }) => ({ value, label, icon })),
]

/**
 * Play Next: a queue within the Backlog, in an order you drag on its page (/play-next). Picked from the same Status
 * menu, but stored apart (`play_next`, the game's place), so a queued game has no status and is still in the Backlog.
 * Icon: Lucide's list-start.
 */
export const PLAY_NEXT = {
  value: 'play_next',
  label: 'Play next',
  icon: ['M16 12H3', 'M16 18H3', 'M10 6H3', 'M21 18V8a2 2 0 0 0-2-2h-5', 'm16 8-2-2 2-2'],
}

export function isPlayNext(item) {
  return item?.play_next != null && !playStatusOf(item)
}

/** The queued games, next up first. */
export function playNextQueue(items) {
  return (items || [])
    .filter((g) => !g.is_wishlist && isPlayable(g) && isPlayNext(g))
    .sort((a, b) => a.play_next - b.play_next || a.id - b.id)
}

/** Only games are played; consoles, figures and the rest have no status. */
export function isPlayable(item) {
  return !item?.item_type || item.item_type === 'game'
}

export function playStatusOf(item) {
  const value = String(item?.play_status || '')
  return PLAY_STATUSES.some((s) => s.value === value) ? value : ''
}

/** Whether an item belongs under one of STATUS_FILTERS ('' is All). */
export function matchesStatusFilter(item, filter) {
  if (!filter) return true
  if (!isPlayable(item)) return false
  const status = playStatusOf(item)
  return filter === 'backlog' ? !status : status === filter
}
