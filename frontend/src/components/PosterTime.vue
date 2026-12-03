<template>
  <!-- How long the game takes, bottom left of its poster (where Popcornhour puts a title's streaming services): a small
       dark pill with a timer, the main story and then main + extras, "15h · 24½h". Only when its times have been
       looked up. Like PosterScore it sits beside the cover rather than inside it, so it isn't carried along when the
       cover grows into the item's page: a box the cover's shape (3:4, from the top) holds it at the cover's bottom.
       Clicks go through to the card. -->
  <div v-if="times" class="poster-time-box">
    <span class="poster-time" :title="times.title">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M10 2h4" />
        <path d="m12 14 3-3" />
        <circle cx="12" cy="14" r="8" />
      </svg>
      <span v-if="times.main">{{ times.main }}</span>
      <span v-if="times.main && times.extra" class="poster-time-sep" aria-hidden="true">·</span>
      <span v-if="times.extra" class="poster-time-extra">{{ times.extra }}</span>
    </span>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  /** The item's saved times to beat: the JSON text the API returns ({ main, extra, … } in hours), or an object. */
  timeToBeat: { type: [String, Object], default: null }
})

/** "45m" under an hour, else to the nearest half hour: "12h", "12½h". */
function short(hours) {
  const h = Number(hours)
  if (!(h > 0)) return ''
  if (h < 1) return `${Math.max(Math.round(h * 60), 1)}m`
  const halves = Math.round(h * 2) / 2
  return `${Math.floor(halves)}${halves % 1 ? '½' : ''}h`
}

/** { main, extra, title }, or null when neither time is known. */
const times = computed(() => {
  let t = props.timeToBeat
  if (typeof t === 'string') {
    try {
      t = JSON.parse(t)
    } catch {
      t = null
    }
  }
  const main = short(t?.main)
  const extra = short(t?.extra)
  if (!main && !extra) return null
  const title = [main && `Main story: ${main}`, extra && `Main + extras: ${extra}`].filter(Boolean).join(' · ')
  return { main, extra, title }
})
</script>

<style scoped>
/* The cover's own box (3:4, full width, from the top), so the pill lands on the cover whatever sits below it. */
.poster-time-box {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  aspect-ratio: 3 / 4;
  z-index: 2;
  pointer-events: none;
}

/* PosterScore's dark pill, bottom left (Popcornhour's bottom-2 / left-2). */
.poster-time {
  position: absolute;
  bottom: 0.5rem;
  left: 0.5rem;
  max-width: calc(100% - 1rem);
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.125rem 0.5rem;
  border-radius: 999px;
  background: rgba(9, 9, 11, 0.9);
  color: var(--text);
  font-size: 11px;
  font-weight: 500;
  line-height: 1rem;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.poster-time svg {
  width: 0.875rem;
  height: 0.875rem;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.poster-time-sep,
.poster-time-extra {
  color: var(--text-muted, rgba(255, 255, 255, 0.7));
}

/* Phone-sized posters (three across): a little smaller, like PosterScore. */
@media (max-width: 767px) {
  .poster-time {
    bottom: 0.375rem;
    left: 0.375rem;
    max-width: calc(100% - 0.75rem);
    padding: 0.125rem 0.375rem;
    font-size: 10px;
    gap: 0.2rem;
  }

  .poster-time svg {
    width: 0.75rem;
    height: 0.75rem;
  }
}
</style>
