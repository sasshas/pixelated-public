/** Matching a database's platform names (IGDB, RAWG) to your own platforms. */

import { platformInfo } from './platformCatalog'

export function normalizeText(value) {
  return String(value || '').toLowerCase().replace(/&/g, ' and ').replace(/[^a-z0-9]+/g, ' ').replace(/\s+/g, ' ').trim()
}

/** Your platforms that are this one: the same name, else the same console ("PlayStation 4" is "PS4", not "PlayStation"). */
export function platformsFor(name, platforms) {
  const n = normalizeText(name)
  if (!n) return []
  const exact = platforms.filter(p => normalizeText(p.name) === n)
  if (exact.length) return exact
  const slug = platformInfo(name).slug
  return slug ? platforms.filter(p => platformInfo(p.name).slug === slug) : []
}

/** A result's platforms that you have, as chips: { platformId, label (IGDB's short name), name }. */
export function chipsFor(result, platforms) {
  if (result?.source !== 'igdb' && result?.source !== 'rawg') return []
  const listed = result.platform_list?.length
    ? result.platform_list
    : (result.platforms || []).map(name => ({ name, abbr: name }))
  const chips = []
  for (const p of listed) {
    const match = platformsFor(p.name, platforms)[0]
    if (match && !chips.some(c => c.platformId === Number(match.id))) {
      chips.push({ platformId: Number(match.id), label: p.abbr || match.name, name: match.name })
    }
  }
  return chips
}
