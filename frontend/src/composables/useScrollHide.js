import { onBeforeUnmount, onMounted, ref } from 'vue'
import { onPageScroll, pageScrollTop } from '../utils/scrollBox'

/**
 * Drives a bar that folds away while you scroll down and comes back the moment you scroll up (ported from
 * disc-vault-keeper's use-scroll-hide, itself from popcornhour).
 *  - hidden:  true while scrolling down (and some way down the page)
 *  - instant: true when the bar was hidden because the router put the page back where you had scrolled to (coming
 *             Back), before you touched it. The bar is then hidden with NO animation, so it is simply not there when
 *             the page appears instead of showing briefly and folding away.
 */
export function useScrollHide() {
  const hidden = ref(false)
  const instant = ref(false)

  let last = 0
  // Until the person touches the page, any scroll is the app's own doing: on coming Back, the router putting the
  // page back where it was. That lands with the bar already hidden, not showing and then folding away.
  let settling = true

  function onScroll() {
    const y = pageScrollTop()
    const dy = y - last
    last = y
    if (settling && y >= 56) {
      instant.value = true
      hidden.value = true
      return
    }
    if (y < 56) hidden.value = false
    else if (dy > 4) hidden.value = true
    else if (dy < -4) hidden.value = false
  }

  function release() {
    if (!settling) return
    settling = false
    instant.value = false // from here the bar animates as usual
  }

  let stopScroll = null

  onMounted(() => {
    last = pageScrollTop()
    stopScroll = onPageScroll(onScroll)
    window.addEventListener('touchstart', release, { passive: true })
    window.addEventListener('wheel', release, { passive: true })
    window.addEventListener('keydown', release)
  })

  onBeforeUnmount(() => {
    stopScroll?.()
    window.removeEventListener('touchstart', release)
    window.removeEventListener('wheel', release)
    window.removeEventListener('keydown', release)
  })

  return { hidden, instant }
}
