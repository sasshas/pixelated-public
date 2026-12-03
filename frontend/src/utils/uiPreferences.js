const STORAGE_KEY = 'collectabase_ui_prefs'

/**
 * How dark the page is, as Popcornhour's Settings -> Appearance -> Theme. AMOLED is the original near-black look;
 * Dark is a softer dark grey (style.css, `[data-theme='dark']`), with lighter cards and stronger edges.
 */
export const THEMES = [
  { id: 'amoled', name: 'AMOLED', hint: "Near black. Easiest on an OLED screen's battery.", swatch: '#0d0d0f', card: '#17181c', edge: 'rgba(255, 255, 255, 0.12)' },
  { id: 'dark', name: 'Dark', hint: 'Dark grey, with clearer edges on pills and cards.', swatch: '#232325', card: '#2e2e30', edge: 'rgba(255, 255, 255, 0.3)' }
]

/**
 * Popcornhour's accent colours. Each is just a hue (OKLCH degrees): style.css derives the accent, its gradient, the
 * glow and the Dark theme's tint from --h, so adding a colour here is all it takes. Violet is Collectabase's own look.
 */
export const ACCENTS = [
  { id: 'blue', name: 'Blue', hue: 255 },
  { id: 'violet', name: 'Violet', hue: 290 },
  { id: 'pink', name: 'Pink', hue: 350 },
  { id: 'red', name: 'Red', hue: 25 },
  { id: 'orange', name: 'Orange', hue: 55 },
  { id: 'green', name: 'Green', hue: 150 },
  { id: 'teal', name: 'Teal', hue: 188 },
  { id: 'cyan', name: 'Cyan', hue: 220 }
]

// The old theme colours, so a saved choice carries over to the nearest accent.
const OLD_THEME_ACCENTS = { indigo: 'violet', emerald: 'green', sunset: 'orange', ocean: 'cyan', rose: 'red', slate: 'blue' }

const DENSITY_OPTIONS = ['comfortable', 'compact']

/** Optional cards on the detail page. All hidden until switched on in Settings. */
export const DETAIL_SECTIONS = [
  { key: 'value', label: 'Current value' },
  { key: 'copy', label: 'My copy' },
  { key: 'prices', label: 'Market prices' },
  { key: 'photos', label: 'Photos' }
]

function defaultDetailSections() {
  return Object.fromEntries(DETAIL_SECTIONS.map(({ key }) => [key, false]))
}

export function defaultUiPrefs() {
  return {
    theme: 'amoled',
    accent: 'violet',
    density: 'comfortable',
    // Liquid glass: frosted see-through panels over a soft glow of the accent colour (style.css). On unless switched off.
    glass: true,
    // Product photos of the consoles on My Collection instead of line icons (components/PlatformCard.vue). Off unless
    // switched on.
    consolePhotos: false,
    // Price Browser, eBay and PriceCharting in the detail page's ⋮ menu. Off unless switched on.
    priceLinks: false,
    detailSections: defaultDetailSections()
  }
}

export function loadUiPrefs() {
  const defaults = defaultUiPrefs()
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return defaults
    const parsed = JSON.parse(raw)
    const theme = THEMES.some((t) => t.id === parsed?.theme) ? parsed.theme : defaults.theme
    const accent = ACCENTS.some((a) => a.id === parsed?.accent)
      ? parsed.accent
      : OLD_THEME_ACCENTS[parsed?.theme] || defaults.accent
    const density = DENSITY_OPTIONS.includes(parsed?.density) ? parsed.density : defaults.density
    const detailSections = defaultDetailSections()
    for (const key of Object.keys(detailSections)) {
      if (parsed?.detailSections?.[key] === true) detailSections[key] = true
    }
    const glass = parsed?.glass !== false
    const consolePhotos = parsed?.consolePhotos === true
    const priceLinks = parsed?.priceLinks === true
    return { theme, accent, density, glass, consolePhotos, priceLinks, detailSections }
  } catch {
    return defaults
  }
}

export function applyUiPrefs(prefs) {
  if (typeof document === 'undefined') return
  const root = document.documentElement
  // AMOLED is the stylesheet's default, so it is the absence of data-theme.
  if (prefs.theme === 'dark') root.setAttribute('data-theme', 'dark')
  else root.removeAttribute('data-theme')
  const hue = ACCENTS.find((a) => a.id === prefs.accent)?.hue
  if (hue === undefined) root.style.removeProperty('--h')
  else root.style.setProperty('--h', String(hue))
  root.setAttribute('data-density', prefs.density)
  if (prefs.glass === false) root.removeAttribute('data-glass')
  else root.setAttribute('data-glass', '')
}

export function saveUiPrefs(prefs) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs))
  } catch {}
}

export function setUiPrefs(next) {
  const prefs = {
    ...defaultUiPrefs(),
    ...next
  }
  applyUiPrefs(prefs)
  saveUiPrefs(prefs)
  return prefs
}
