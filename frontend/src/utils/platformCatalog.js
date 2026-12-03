/**
 * What the platforms page knows about each platform: its icon (utils/platformIcons.js), its maker (to tint the card),
 * its release year (to order the shelf, newest first) and whether it is current generation (pinned at the top, A-Z:
 * Switch 2, PS5, Xbox One, Xbox Series).
 *
 * Platform names come from the user's database and imports, so they are matched loosely ("PS5", "Playstation 5",
 * "Xbox Series X" all count). Most specific patterns first: "Switch 2" before "Switch", "Xbox 360" before "Xbox".
 */

import { PLATFORM_ICONS } from './platformIcons'

const N = 'nintendo'
const S = 'sony'
const M = 'microsoft'
const G = 'sega'

const CATALOG = [
  // Current generation: pinned at the top of the platforms page, in name order.
  { re: /switch\s*2/, year: 2025, current: true, icon: 'switch-2', brand: N },
  { re: /xbox\s*series|series\s*[xs]\b/, year: 2020, current: true, icon: 'xbox-series', brand: M },
  { re: /xbox\s*one/, year: 2013, current: true, icon: 'xbox-one', brand: M },
  { re: /(playstation|ps)\s*5/, year: 2020, current: true, icon: 'ps5', brand: S },

  { re: /switch/, year: 2017, icon: 'switch', brand: N },
  { re: /(playstation|ps)\s*4/, year: 2013, icon: 'ps4', brand: S },
  { re: /wii\s*u/, year: 2012, icon: 'wii-u', brand: N },
  { re: /vita/, year: 2011, icon: 'ps-vita', brand: S },
  { re: /3ds/, year: 2011, icon: '3ds', brand: N },
  { re: /(playstation|ps)\s*3/, year: 2006, icon: 'ps3', brand: S },
  { re: /wii/, year: 2006, icon: 'wii', brand: N },
  { re: /xbox\s*360/, year: 2005, icon: 'xbox-360', brand: M },
  { re: /\bpsp\b|playstation\s*portable/, year: 2004, icon: 'psp', brand: S },
  { re: /\bdsi?\b|nintendo\s*ds/, year: 2004, icon: 'ds', brand: N },
  { re: /game\s*boy\s*advance|\bgba\b/, year: 2001, icon: 'gba', brand: N },
  { re: /game\s*cube|\bngc\b/, year: 2001, icon: 'gamecube', brand: N },
  { re: /xbox/, year: 2001, icon: 'xbox', brand: M },
  { re: /(playstation|ps)\s*2/, year: 2000, icon: 'ps2', brand: S },
  { re: /dreamcast/, year: 1998, icon: 'dreamcast', brand: G },
  { re: /game\s*boy\s*colou?r|\bgbc\b/, year: 1998, icon: 'gbc', brand: N },
  { re: /nintendo\s*64|\bn64\b/, year: 1996, icon: 'n64', brand: N },
  { re: /saturn/, year: 1994, icon: 'saturn', brand: G },
  { re: /(playstation|ps)\s*(1|one)?$|\bpsx\b|\bps1\b/, year: 1994, icon: 'ps1', brand: S },
  { re: /virtual\s*boy/, year: 1995, icon: 'virtual-boy', brand: N },
  { re: /\bsnes\b|super\s*nintendo|super\s*famicom/, year: 1990, icon: 'snes', brand: N },
  { re: /game\s*gear/, year: 1990, icon: 'game-gear', brand: G },
  { re: /game\s*boy/, year: 1989, icon: 'game-boy', brand: N },
  { re: /genesis|mega\s*drive/, year: 1988, icon: 'genesis', brand: G },
  { re: /master\s*system/, year: 1985, icon: 'master-system', brand: G },
  { re: /\bnes\b|famicom|nintendo\s*entertainment/, year: 1983, icon: 'nes', brand: N },
  { re: /^pc$|windows|steam|\bdos\b|linux|mac\s*os/, icon: 'pc' },
]

/**
 * The consoles with a product photo, for Settings -> Appearance -> Console photos: small thumbnails in
 * public/platform-art named after the icon, cut down from the full-size originals in backend/static/console-fallbacks
 * (those are 3-21 MB each, far too heavy for a page that shows a dozen at once).
 */
const PHOTOS = new Set([
  'switch-2', 'switch', 'ps5', 'ps4', 'ps3', 'ps2', 'ps1', 'psp', 'ps-vita', 'xbox-series', 'xbox-one', 'xbox-360',
  'xbox', 'wii-u', 'wii', '3ds', 'ds', 'gba', 'gbc', 'game-boy', 'gamecube', 'n64', 'snes', 'nes', 'virtual-boy',
])

/** slug: the platform's short name ('n64', 'ps2', 'switch-2'), null for one not known.
 * @returns {{ year: number|null, current: boolean, icon: string, image: string|null, brand: string|null, slug: string|null }} */
export function platformInfo(name) {
  const n = String(name || '').toLowerCase().trim()
  const hit = CATALOG.find(entry => entry.re.test(n))
  return {
    year: hit?.year ?? null,
    current: !!hit?.current,
    icon: PLATFORM_ICONS[hit?.icon] || PLATFORM_ICONS.generic,
    image: PHOTOS.has(hit?.icon) ? `/platform-art/${hit.icon}.jpg` : null,
    brand: hit?.brand ?? null,
    slug: hit?.icon ?? null,
  }
}
