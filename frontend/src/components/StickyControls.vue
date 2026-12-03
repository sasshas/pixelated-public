<template>
  <div
    ref="el"
    class="page-bar"
    :class="{ stuck, hidden, instant }"
  >
    <slot />
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useScrollHide } from '../composables/useScrollHide'
import { onPageScroll } from '../utils/scrollBox'

/**
 * A page's toolbar (search, pills, count and sort), as Popcornhour's StickyControls; its controls use the .tb classes
 * in style.css. On a phone it sticks to the top (wider screens: just a normal block): clear see-through glass with a
 * hairline once it is stuck, folding up out of sight while scrolling down and back the moment you scroll up. Its own component so the bar hiding and
 * showing redraws only the bar, not the grid below it.
 *
 * On a phone that draws under its status bar, the bar's glass reaches up under the status bar, so it is one piece from
 * the top of the screen down: it is taller by the status bar's height (padding) and pulled up by the same amount
 * (negative margin), so at rest the controls sit where they would anyway. That extra top part overlaps the heading, so
 * the bar lets taps through and only its controls take them.
 */
const { hidden, instant } = useScrollHide()
const el = ref(null)
const stuck = ref(false)
let stopScroll = null

function check() {
  const node = el.value
  if (!node) return
  stuck.value = getComputedStyle(node).position === 'sticky' && node.getBoundingClientRect().top <= 0.5
}

onMounted(() => {
  check()
  stopScroll = onPageScroll(check)
  window.addEventListener('resize', check)
})

onBeforeUnmount(() => {
  stopScroll?.()
  window.removeEventListener('resize', check)
})
</script>

<style scoped>
/* The phone layout (no sidebar, the floating bottom bar): App.vue's breakpoint. */
@media (max-width: 768px) {
  .page-bar {
    position: sticky;
    top: 0;
    z-index: 30;
    /* Reach the screen edges past the page's own side padding, then put it back. */
    margin: calc(0.5rem - env(safe-area-inset-top)) calc(-1 * var(--container-padding)) 0.75rem;
    padding: calc(0.5rem + env(safe-area-inset-top)) var(--container-padding) 0.5rem;
    transform-origin: top;
    pointer-events: none;
    clip-path: inset(-4px);
    opacity: 1;
    transition: clip-path 350ms ease-out, opacity 350ms ease-out, background-color 350ms ease-out;
  }
  .page-bar > :deep(*) {
    pointer-events: auto;
  }

  /* Leaving: folds up into its own top edge while fading. (The -4px keeps focus rings from being clipped.) */
  .page-bar.hidden {
    clip-path: inset(-4px -4px 100% -4px);
    opacity: 0;
    transition-timing-function: ease-in;
  }
  .page-bar.hidden > :deep(*) {
    pointer-events: none;
  }

  /* Coming Back to where you had scrolled, the bar is already hidden when the page appears: no fold animation. */
  .page-bar.instant {
    transition: none;
  }

  /* Stuck: Popcornhour's clear glass (the page's colour at 30%, heavily blurred) with a faint white hairline, so the
     covers show through, blurred. One blurred bar, so it costs nothing. (The hairline is a shadow, not a border, so
     the bar does not grow by a pixel when it sticks.) */
  .page-bar.stuck {
    background-color: color-mix(in srgb, var(--bg) 30%, transparent);
    -webkit-backdrop-filter: blur(24px);
    backdrop-filter: blur(24px);
    box-shadow: inset 0 -1px 0 rgba(255, 255, 255, 0.1);
  }
}
</style>
