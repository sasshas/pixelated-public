/**
 * How a game plays, as saved on the item (`play_modes`, JSON) and on IGDB's page for a game: single player, couch and
 * online co-op and multiplayer with their most players, split-screen and the like, and the player perspective.
 * The backend's lookup_service.play_modes_from_igdb says what each key means. A count is a number of players, or
 * `true` when IGDB says there is such a mode without saying for how many.
 *
 * Each icon is Lucide's, as one path (several subpaths in one `d`), so it suits ToolbarMenu's options too.
 */

export const PLAY_ICONS = {
  user: 'M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2 M12 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8z',
  users:
    'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M9 3a4 4 0 1 0 0 8 4 4 0 0 0 0-8z M22 21v-2a4 4 0 0 0-3-3.87 M16 3.13a4 4 0 0 1 0 7.75',
  sofa:
    'M20 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3 M2 16a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a2 2 0 0 0-4 0v1.5a.5.5 0 0 1-.5.5h-11a.5.5 0 0 1-.5-.5V11a2 2 0 0 0-4 0z M4 18v2 M20 18v2 M12 4v9',
  globe: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20 M2 12h20',
  swords:
    'M14.5 17.5 3 6V3h3l11.5 11.5 M13 19l6-6 M16 16l4 4 M19 21l2-2 M14.5 6.5 18 3h3v3l-3.5 3.5 M5 14l4 4 M7 17l-3 3 M3 19l2 2',
  split: 'M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z M12 3v18',
  network: 'M16 16h6v6h-6z M2 16h6v6H2z M9 2h6v6H9z M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3 M12 12V8',
  dropIn: 'M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4 M10 17l5-5-5-5 M15 12H3',
  crown:
    'M11.562 3.266a.5.5 0 0 1 .876 0L15.39 8.87a1 1 0 0 0 1.516.294L21.183 5.5a.5.5 0 0 1 .798.519l-2.834 10.246a1 1 0 0 1-.956.734H5.81a1 1 0 0 1-.957-.734L2.02 6.02a.5.5 0 0 1 .798-.519l4.276 3.664a1 1 0 0 0 1.516-.294z M5 21h14',
  eye:
    'M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0 M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',
  crosshair: 'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20z M22 12h-4 M6 12H2 M12 6V2 M12 22v-4',
  headset: 'M2 8a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-4l-2-3h-4l-2 3H4a2 2 0 0 1-2-2z',
  filter: 'M22 3H2l8 9.46V19l4 2v-8.54z',
}

/** The player perspectives, as IGDB has them. */
export const PERSPECTIVES = [
  { value: 'first_person', label: 'First person' },
  { value: 'third_person', label: 'Third person' },
  { value: 'top_down', label: 'Top-down / isometric' },
  { value: 'side_view', label: 'Side view' },
  { value: 'vr', label: 'Virtual reality' },
  { value: 'text', label: 'Text' },
  { value: 'auditory', label: 'Audio' },
]

/** The modes the edit form can switch on and off (the counts are edited beside them). */
export const MODE_FLAGS = [
  { value: 'single', label: 'Single player' },
  { value: 'split_screen', label: 'Split-screen' },
  { value: 'lan', label: 'LAN' },
  { value: 'drop_in', label: 'Drop-in / drop-out' },
  { value: 'campaign_coop', label: 'Campaign co-op' },
  { value: 'mmo', label: 'MMO' },
  { value: 'battle_royale', label: 'Battle royale' },
]

/** The player counts the edit form has, each a "has it" switch with an optional most-players number. */
export const MODE_COUNTS = [
  { value: 'local_coop', label: 'Couch co-op', hint: 'Together on one screen or console' },
  { value: 'local_versus', label: 'Local multiplayer', hint: 'Most players on one console, versus included' },
  { value: 'online_coop', label: 'Online co-op' },
  { value: 'online_versus', label: 'Online multiplayer', hint: 'Most players online, versus included' },
]

/** The saved play modes: null when never looked up, {} when nothing is known. */
export function parsePlayModes(raw) {
  if (raw == null || raw === '') return null
  if (typeof raw === 'object') return raw
  try {
    const parsed = JSON.parse(raw)
    return parsed && typeof parsed === 'object' && !Array.isArray(parsed) ? parsed : {}
  } catch {
    return {}
  }
}

/** The most players of a count (0 when there's no number, or no such mode). */
export function players(value) {
  const n = Number(value)
  return value !== true && Number.isFinite(n) && n > 1 ? n : 0
}

const has = (value) => value === true || players(value) > 0
const upTo = (value) => (players(value) ? `up to ${players(value)}` : '')

/** Whether anything is known about how it plays (the "edited" mark and the ids aside). */
export function hasPlayModes(modes) {
  if (!modes) return false
  return Object.keys(modes).some((k) => !['edited', 'igdb_id', 'platform'].includes(k))
}

/**
 * The chips for how it plays, in order: players first, then the perspective.
 * genres: the game's genre names, so first person + Shooter reads "First-person shooter".
 * Each: { key, label, detail, icon, title, kind: 'players' | 'feature' | 'view' }.
 */
export function playModeChips(modes, genres = []) {
  if (!modes) return []
  const chips = []
  const add = (key, label, icon, { detail = '', title = '', kind = 'players' } = {}) =>
    chips.push({ key, label, detail, icon, title: title || [label, detail].filter(Boolean).join(', '), kind })

  if (modes.single) add('single', 'Single player', PLAY_ICONS.user)
  if (has(modes.local_coop)) {
    add('local_coop', 'Couch co-op', PLAY_ICONS.sofa, {
      detail: upTo(modes.local_coop),
      title: `Co-op together on one console${players(modes.local_coop) ? `, up to ${players(modes.local_coop)} players` : ''}`,
    })
  }
  // The most players on one console, when it's more than co-op allows (or there's no co-op): versus, party games.
  if (has(modes.local_versus) && (!has(modes.local_coop) || players(modes.local_versus) > players(modes.local_coop))) {
    add('local_versus', 'Local multiplayer', PLAY_ICONS.swords, {
      detail: upTo(modes.local_versus),
      title: `On one console${players(modes.local_versus) ? `, up to ${players(modes.local_versus)} players` : ''}`,
    })
  }
  if (has(modes.online_coop)) {
    add('online_coop', 'Online co-op', PLAY_ICONS.globe, {
      detail: upTo(modes.online_coop),
      title: `Co-op online${players(modes.online_coop) ? `, up to ${players(modes.online_coop)} players` : ''}`,
    })
  }
  if (has(modes.online_versus) && (!has(modes.online_coop) || players(modes.online_versus) > players(modes.online_coop))) {
    add('online_versus', 'Online multiplayer', PLAY_ICONS.globe, {
      detail: upTo(modes.online_versus),
      title: `Online${players(modes.online_versus) ? `, up to ${players(modes.online_versus)} players` : ''}`,
    })
  }
  // IGDB says co-op or multiplayer, but not where or for how many.
  const anyCoop = ['local_coop', 'online_coop'].some((k) => has(modes[k]))
  const anyMulti = anyCoop || ['local_versus', 'online_versus'].some((k) => has(modes[k]))
  if (modes.coop && !anyCoop) add('coop', 'Co-op', PLAY_ICONS.users)
  if (modes.multiplayer && !anyMulti && !modes.coop) add('multiplayer', 'Multiplayer', PLAY_ICONS.users)
  if (modes.mmo) add('mmo', 'MMO', PLAY_ICONS.globe, { title: 'Massively multiplayer online' })
  if (modes.battle_royale) add('battle_royale', 'Battle royale', PLAY_ICONS.crown)

  if (modes.split_screen) add('split_screen', 'Split-screen', PLAY_ICONS.split, { kind: 'feature' })
  if (modes.campaign_coop) add('campaign_coop', 'Campaign co-op', PLAY_ICONS.users, { kind: 'feature', title: 'The story can be played in co-op' })
  if (modes.drop_in) add('drop_in', 'Drop-in', PLAY_ICONS.dropIn, { kind: 'feature', title: 'Players can join and leave at any time' })
  if (modes.lan) add('lan', 'LAN', PLAY_ICONS.network, { kind: 'feature', title: 'Co-op over a local network' })

  const shooter = genres.some((g) => /shooter/i.test(String(g)))
  const views = modes.perspectives || []
  // Both first and third person (Returnal's house, a game with a camera switch): one chip, not two.
  const both = views.includes('first_person') && views.includes('third_person')
  for (const value of views) {
    const view = PERSPECTIVES.find((p) => p.value === value)
    if (!view) continue
    if (both && value === 'third_person') continue
    if (both && value === 'first_person') {
      if (shooter) add(value, 'First & third-person shooter', PLAY_ICONS.crosshair, { kind: 'view' })
      else add(value, 'First & third person', PLAY_ICONS.eye, { kind: 'view', title: 'First and third person perspectives' })
      continue
    }
    if (shooter && value === 'first_person') add(value, 'First-person shooter', PLAY_ICONS.crosshair, { kind: 'view' })
    else if (shooter && value === 'third_person') add(value, 'Third-person shooter', PLAY_ICONS.crosshair, { kind: 'view' })
    else if (value === 'vr') add(value, 'VR', PLAY_ICONS.headset, { kind: 'view', title: 'Virtual reality' })
    else add(value, view.label, PLAY_ICONS.eye, { kind: 'view', title: `${view.label} perspective` })
  }
  return chips
}

/** The collection's "Players" choices: [{ value, label, icon, test(modes) }]. Anything two or more can play on one
 *  console comes first: IGDB seldom marks local co-op as such (often just "co-op" and the most players on one
 *  console), so "Couch co-op" alone misses most couch games. */
export const PLAYER_FILTERS = [
  {
    value: 'local',
    label: 'Couch / local (2+)',
    icon: PLAY_ICONS.sofa,
    test: (m) => has(m.local_coop) || has(m.local_versus) || !!m.split_screen,
  },
  { value: 'couch', label: 'Couch co-op', icon: PLAY_ICONS.users, test: (m) => has(m.local_coop) },
  {
    value: 'party',
    label: '3+ on one console',
    icon: PLAY_ICONS.swords,
    test: (m) => Math.max(players(m.local_coop), players(m.local_versus)) >= 3,
  },
  { value: 'split', label: 'Split-screen', icon: PLAY_ICONS.split, test: (m) => !!m.split_screen },
  { value: 'online_coop', label: 'Online co-op', icon: PLAY_ICONS.globe, test: (m) => has(m.online_coop) },
  {
    value: 'online',
    label: 'Online multiplayer',
    icon: PLAY_ICONS.globe,
    test: (m) => has(m.online_coop) || has(m.online_versus) || !!m.mmo || !!m.battle_royale,
  },
  { value: 'coop', label: 'Any co-op', icon: PLAY_ICONS.users, test: (m) => !!m.coop || has(m.local_coop) || has(m.online_coop) },
  { value: 'single', label: 'Single player', icon: PLAY_ICONS.user, test: (m) => !!m.single },
]

/** The collection's "View" choices (the player perspective). */
export const VIEW_FILTERS = PERSPECTIVES.filter((p) => !['text', 'auditory'].includes(p.value)).map((p) => ({
  value: p.value,
  label: p.label,
  icon: p.value === 'vr' ? PLAY_ICONS.headset : PLAY_ICONS.eye,
  test: (m) => (m.perspectives || []).includes(p.value),
}))
