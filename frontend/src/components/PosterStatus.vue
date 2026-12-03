<template>
  <!-- Where you are with a game, top right of its poster, as Popcornhour's watched / watching / watchlist badges: a
       small coloured circle with the status's icon and a light ring, poking a little above the poster's top edge.
       Backlog (no status) and items that aren't games show nothing. Like PosterScore it sits beside the cover, not
       inside it, so it isn't clipped by the cover or carried along when the cover grows into the item's page.
       Clicks go through to the card. -->
  <span
    v-if="status"
    class="poster-status"
    :class="`poster-status-${status.value}`"
    :title="status.label"
    role="img"
    :aria-label="status.label"
  >
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path v-for="d in status.icon" :key="d" :d="d" />
    </svg>
  </span>
</template>

<script setup>
import { computed } from 'vue'
import { PLAY_STATUSES, isPlayable, playStatusOf } from '../utils/playStatus'

const props = defineProps({
  /** The item, as the API returns it (its play_status and item_type). */
  item: { type: Object, required: true }
})

const status = computed(() => {
  if (!isPlayable(props.item)) return null
  const value = playStatusOf(props.item)
  return PLAY_STATUSES.find(s => s.value === value) || null
})
</script>

<style scoped>
/* Popcornhour's size-8 circle with a 2px border in a lighter shade, -top-1.5 / right-2. */
.poster-status {
  position: absolute;
  top: -0.375rem;
  right: 0.5rem;
  z-index: 2;
  width: 2rem;
  height: 2rem;
  display: grid;
  place-items: center;
  border-radius: 999px;
  border: 2px solid;
  color: #fff;
  pointer-events: none;
}

.poster-status svg {
  width: 1rem;
  height: 1rem;
  fill: none;
  stroke: currentColor;
  stroke-width: 2.5;
  stroke-linecap: round;
  stroke-linejoin: round;
}

/* Playing is Popcornhour's watching (blue, filled play nudged right so it looks centred); Completed its watched
   (green, a heavier tick). */
.poster-status-playing { background: #3b82f6; border-color: #bfdbfe; }
.poster-status-playing svg { fill: currentColor; transform: translateX(1px); }
.poster-status-completed { background: #22c55e; border-color: #bbf7d0; }
.poster-status-completed svg { stroke-width: 3; }
.poster-status-paused { background: #f59e0b; border-color: #fde68a; }
.poster-status-paused svg { fill: currentColor; }
.poster-status-dropped { background: #ef4444; border-color: #fecaca; }

/* Phone-sized posters (three across): size-5 with a 1.5px border, -top-1 / right-1.5. */
@media (max-width: 767px) {
  .poster-status {
    top: -0.25rem;
    right: 0.375rem;
    width: 1.25rem;
    height: 1.25rem;
    border-width: 1.5px;
  }

  .poster-status svg {
    width: 0.75rem;
    height: 0.75rem;
  }
}
</style>
