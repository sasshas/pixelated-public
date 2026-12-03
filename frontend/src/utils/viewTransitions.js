/**
 * Page-change animations (ported from Popcornhour's router view transitions and src/lib/peek.ts).
 *
 * - Every page change cross-fades quickly (styles in style.css).
 * - Switching between the main tabs (Home / Collection / Wishlist / Settings, and Stats and Prices) does a "fade through" instead, with the
 *   bottom bar and the sidebar lifted out of the fade so they never flicker.
 * - The cover you tap in a grid moves and grows into the cover on the item's page, and on the way back the big
 *   cover shrinks back into its card ("hero-poster").
 *
 * Browsers without view transitions (or with reduced motion) change page at once, as before.
 */
import { nextTick } from 'vue'

export const HERO_POSTER = 'hero-poster'

const TAB_PATHS = new Set(['/', '/library', '/wishlist', '/more', '/stats', '/prices'])

const supported = () =>
  typeof document !== 'undefined' &&
  typeof document.startViewTransition === 'function' &&
  !window.matchMedia('(prefers-reduced-motion: reduce)').matches

function clearHeroNames() {
  for (const el of document.querySelectorAll('[data-hero]')) {
    el.style.removeProperty('view-transition-name')
  }
}

/**
 * Call from a card's click handler with the card element. Names the card's cover box (the element with
 * `data-hero="game:123"`) so the browser grows it into the cover of the page being opened. Only one element on a
 * page may carry the name (two would cancel the whole animation), so any other card gives it up first.
 */
export function markHeroPoster(card) {
  if (!card || !supported()) return
  clearHeroNames()
  const box = card.querySelector('[data-hero]')
  if (box) box.style.setProperty('view-transition-name', HERO_POSTER)
}

/**
 * The way back: once the page being returned to is drawn (and scrolled), name the card of the item being left so the
 * big cover shrinks back into it. Only when that card is on screen; otherwise the cover would fly off the edge.
 */
function returnHeroPoster(from) {
  // An item's page (/game/12, cards marked "game:12") or a game from IGDB (/igdb/1022, cards marked "igdb:1022").
  const m = /^\/(game|igdb)\/([^/]+)\/?$/.exec(from.path)
  if (!m) return null
  const box = document.querySelector(`[data-hero="${m[1]}:${CSS.escape(m[2])}"]`)
  if (!box) return null
  const r = box.getBoundingClientRect()
  if (r.bottom <= 0 || r.top >= window.innerHeight || r.width === 0) return null
  clearHeroNames()
  box.style.setProperty('view-transition-name', HERO_POSTER)
  return box
}

/** Give the new page's cover image a moment to decode, so the poster lands on a picture rather than an empty box. */
async function heroImageReady() {
  const img = document.querySelector('.hero-target img')
  if (!img || typeof img.decode !== 'function') return
  await Promise.race([img.decode().catch(() => {}), new Promise((r) => setTimeout(r, 150))])
}

export function installViewTransitions(router) {
  let finishDom = null

  router.beforeResolve((to, from) => {
    // A new page change while the last one is still drawing: let the last one finish first.
    if (finishDom) {
      const pending = finishDom
      finishDom = null
      pending()
    }
    // First load, or the same page with a new query (filters, searches): no page-change animation.
    if (!supported() || !from.matched.length || to.path === from.path) return

    const root = document.documentElement
    const isTab = TAB_PATHS.has(to.path) && TAB_PATHS.has(from.path)
    root.dataset.vt = isTab ? 'tab' : 'page'

    return new Promise((resolveGuard) => {
      const transition = document.startViewTransition(
        () =>
          new Promise((resolveDom) => {
            // The old page has been captured: let the navigation go ahead, and finish once the new page is drawn.
            finishDom = async () => {
              const back = returnHeroPoster(from)
              await heroImageReady()
              resolveDom()
              if (back) transition.finished.finally(() => back.style.removeProperty('view-transition-name'))
            }
            resolveGuard()
          })
      )
      transition.finished.finally(() => {
        delete root.dataset.vt
      })
      // If the old page can't be captured (e.g. the tab is hidden), don't hold the navigation up.
      transition.ready.catch(() => resolveGuard())
    })
  })

  router.afterEach(async () => {
    const finish = finishDom
    finishDom = null
    if (!finish) return
    // Wait for Vue to draw the new page and for the router's scroll to land (it runs a few microtasks after the
    // render) before the new page is captured. A message hop rather than setTimeout(0): timers can be clamped, and
    // the screen stays frozen on the old page until this resolves.
    await nextTick()
    await new Promise((r) => {
      const ch = new MessageChannel()
      ch.port1.onmessage = () => r()
      ch.port2.postMessage(0)
    })
    await finish()
  })
}
