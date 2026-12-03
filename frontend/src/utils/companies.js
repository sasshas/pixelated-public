/**
 * Which developer and publisher names count as the same company, for the company links on an item's page
 * (/collection?company=<name>). The names stored on items are never changed: this only decides what a link finds.
 *
 * Two names match when they are the same once tidied up (companyKey): case, accents, punctuation and spaces are
 * ignored, and so are legal endings (Inc., Ltd., Co., Corporation, LLC...) and regional arms ("of America", "Europe",
 * "USA"). So "Rare, Ltd." matches "Rare", "Ubi Soft" matches "Ubisoft" and "Nintendo of America, Inc." matches
 * "Nintendo". Words such as "Games", "Studios" or "Entertainment" are not ignored, as they can be the only difference
 * between two companies (Epic Games and Epic Entertainment, Monolith Productions and Monolith Software). Names that are
 * the same company but spelled differently are listed in ALIASES instead.
 */

/** Each company, by the name its page is headed with, and its other names. */
const ALIASES = [
  { name: 'Electronic Arts', also: ['EA Games'] },
  { name: 'Sony Interactive Entertainment', also: ['Sony Computer Entertainment', 'SCEA', 'SCEE', 'SCEJ', 'SIE', 'SIEE'] },
  { name: 'Microsoft', also: ['Microsoft Studios', 'Microsoft Game Studios', 'Xbox Game Studios'] },
  { name: 'Ubisoft', also: ['Ubisoft Entertainment'] },
  { name: 'Remedy Entertainment', also: ['Remedy'] },
  { name: 'Guerrilla Games', also: ['Guerrilla', 'Guerilla'] },
  { name: 'Konami', also: ['Konami Digital Entertainment'] },
  { name: 'Koei Tecmo', also: ['Koei Tecmo Games', 'Tecmo Koei'] },
  { name: 'Bandai Namco', also: ['Bandai Namco Entertainment', 'Bandai Namco Games', 'Namco Bandai', 'Namco Bandai Games'] },
  { name: 'Warner Bros. Interactive Entertainment', also: ['Warner Bros Interactive', 'WB Games', 'Warner Bros. Games'] },
  { name: 'NetherRealm Studios', also: ['NetherRealm'] },
  { name: 'Sega AM2', also: ['AM2'] },
  { name: 'HAL Laboratory', also: ['HAL Labs'] },
  { name: 'Crytek UK', also: ['Crytek UK (Free Radical D)'] },
  { name: 'SNK', also: ['SNK Playmore'] },
  { name: 'Square', also: ['SquareSoft'] },
  { name: 'Sega', also: ['Sega Enterprises'] },
  { name: 'LucasArts', also: ['LucasArts Entertainment Company', 'Lucas Arts Entertainment'] },
  { name: 'Rare', also: ['Rareware'] },
  { name: 'Disney Interactive', also: ['Disney Interactive Studios', 'Disney Games'] },
  { name: 'Fox Interactive', also: ['FOX'] },
  { name: 'Crytek', also: ['Crytek Studios'] },
  { name: 'Criterion Games', also: ['Criterion', 'Criterion Studios'] },
  { name: 'Eurocom', also: ['Eurocom Entertainment'] },
  { name: 'Sabotage Studio', also: ['Sabotage'] },
  { name: 'GameTrust', also: ['GameTrust Games'] },
  { name: 'Valve', also: ['Valve Software'] },
  { name: 'Team17', also: ['Team17 Digital'] },
  { name: 'Acclaim', also: ['Acclaim Entertainment'] },
  { name: 'Aspyr', also: ['Aspyr Media'] },
  { name: 'Capybara Games', also: ['Capybara'] },
  { name: 'Hudson Soft', also: ['Hudson'] },
  { name: 'Midway', also: ['Midway Games', 'Midway Home Entertainment'] },
  { name: 'Rebellion', also: ['Rebellion Software'] },
  { name: 'Probe', also: ['Probe Entertainment'] },
  { name: 'Ocean', also: ['Ocean Software'] },
  { name: 'Beam Team', also: ['Beam Team Games'] },
  { name: 'Sucker Punch', also: ['Sucker Punch Productions'] },
  { name: 'Double Fine', also: ['Double Fine Productions', 'Double Fine Presents'] },
  { name: 'Frontier Developments', also: ['Frontier Development'] },
  { name: 'Focus Entertainment', also: ['Focus Home Interactive'] },
  { name: 'Curve Games', also: ['Curve Digital'] },
  { name: 'Humble Games', also: ['Humble Bundle'] },
  { name: 'Kojima Productions', also: ['Hideo Kojima Productions'] }
]

/** Legal endings, ignored at the end of a name ("Co., Ltd." and "Pty. Ltd." are two of them). */
const LEGAL = new Set(['inc', 'incorporated', 'ltd', 'limited', 'llc', 'co', 'company', 'corp', 'corporation',
  'gmbh', 'sa', 'plc', 'pty', 'ab', 'kk'])
/** Regional arms, ignored at the end of a name, with or without "of" ("Sega of America", "Sega Europe"). */
const REGIONS = new Set(['america', 'europe', 'japan', 'usa'])

/** The name tidied up, before aliases: "Nintendo of America, Inc." → "nintendo". */
function tidy(name) {
  const words = String(name ?? '')
    .normalize('NFD').replace(/[̀-ͯ]/g, '') // Montréal → Montreal
    .toLowerCase()
    .replace(/[.']/g, '') // "L.L.C." → "llc", "We're" → "were"
    .split(/[^a-z0-9]+/)
    .filter(Boolean)
  // Drop legal endings and regional arms from the end, in any order, but never the whole name.
  for (;;) {
    const last = words[words.length - 1]
    if (words.length > 1 && (LEGAL.has(last) || REGIONS.has(last))) words.pop()
    else if (words.length > 1 && last === 'of') words.pop()
    else break
  }
  return words.join('')
}

const ALIAS_OF = new Map()
for (const company of ALIASES) {
  for (const n of [company.name, ...company.also]) ALIAS_OF.set(tidy(n), company)
}

const keyCache = new Map()

/** What a name is matched by: names with the same key are the same company. */
export function companyKey(name) {
  let key = keyCache.get(name)
  if (key === undefined) {
    const tidied = tidy(name)
    const company = ALIAS_OF.get(tidied)
    key = company ? tidy(company.name) : tidied
    keyCache.set(name, key)
  }
  return key
}

/** The other names a company is known by in ALIASES (its usual name first), or just the name as given. */
export function companyAliases(name) {
  const given = String(name ?? '').trim()
  const company = ALIAS_OF.get(tidy(given))
  return company ? [company.name, ...company.also] : [given]
}

/** The heading for a company's page: its usual name for a listed alias, else the name as given. */
export function companyName(name) {
  const given = String(name ?? '').trim()
  return ALIAS_OF.get(tidy(given))?.name ?? given
}
