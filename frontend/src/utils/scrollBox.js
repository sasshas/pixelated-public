/**
 * Where the page scrolls. On a phone it is the app's own box (App.vue's .app-layout, exactly one screen tall), not the
 * browser window: phone browsers hide their address bar when the window scrolls, which resizes the screen and made the
 * floating bottom bar jump up and down. With the window never scrolling the address bar stays put, and so does the
 * bar (Popcornhour does the same). On a computer the window scrolls as usual.
 */
export function scrollBox() {
  const el = document.querySelector('.app-layout')
  return el && getComputedStyle(el).overflowY === 'auto' ? el : null
}

/** How far the page is scrolled, wherever it scrolls. */
export function pageScrollTop() {
  const box = scrollBox()
  return box ? box.scrollTop : window.scrollY
}

/**
 * Calls `fn` whenever the page scrolls, in the box or the window. Returns the function that stops it.
 * (Scroll events don't bubble, but a capturing listener on the document hears the box's as well as the window's.)
 */
export function onPageScroll(fn) {
  document.addEventListener('scroll', fn, { capture: true, passive: true })
  return () => document.removeEventListener('scroll', fn, { capture: true })
}
