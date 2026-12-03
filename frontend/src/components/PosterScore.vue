<template>
  <!-- The Metacritic score on a poster (or OpenCritic's, when there's no Metascore), top left, in Popcornhour's
       poster score pill: a small dark rounded pill with the logo and the score, poking a little above the poster.
       It sits beside the cover (not inside it), so it isn't clipped by the cover or carried along when the cover
       grows into the item's page. Clicks go through to the card. -->
  <span v-if="badge" class="poster-score" :title="`${badge.name}: ${badge.value}`">
    <img v-if="badge.logo" :src="badge.logo" :alt="badge.name" class="poster-score-icon" />
    <svg v-else class="poster-score-icon poster-score-star" viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 2.5l2.94 5.96 6.56.95-4.75 4.63 1.12 6.54L12 17.5l-5.87 3.08 1.12-6.54L2.5 9.41l6.56-.95z" />
    </svg>
    {{ badge.value }}
  </span>
</template>

<script setup>
import { computed } from 'vue'
import metacriticLogo from '../assets/ratings/metacritic.png'
import opencriticLogo from '../assets/ratings/opencritic.svg'

const props = defineProps({
  /** The item's saved scores: the JSON text the API returns, or an already parsed object. */
  scores: { type: [String, Object], default: null },
  /** IGDB's rating (0-100), shown with a star when there's no Metascore or OpenCritic score (the home rails, for
      games you don't have). */
  igdb: { type: Number, default: null }
})

/** The Metascore, else OpenCritic's Top Critic Average, else IGDB's rating: { name, logo, value }, or null. */
const badge = computed(() => {
  let s = props.scores
  if (typeof s === 'string') {
    try {
      s = JSON.parse(s)
    } catch {
      s = null
    }
  }
  const metascore = Math.round(Number(s?.metacritic))
  if (metascore > 0) return { name: 'Metacritic', logo: metacriticLogo, value: metascore }
  const opencritic = Math.round(Number(s?.opencritic))
  if (opencritic > 0) return { name: 'OpenCritic', logo: opencriticLogo, value: opencritic }
  const igdb = Math.round(Number(props.igdb))
  if (igdb > 0) return { name: 'IGDB rating', logo: null, value: igdb }
  return null
})
</script>

<style scoped>
/* A little above the poster's top edge, so a sliver of it pokes out over it (Popcornhour's -top-1.5 / left-2). */
.poster-score {
  position: absolute;
  top: -0.375rem;
  left: 0.5rem;
  z-index: 2;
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
  pointer-events: none;
}

.poster-score-icon {
  width: 0.875rem;
  height: 0.875rem;
  object-fit: contain;
}

/* The IGDB fallback: a gold star, as Popcornhour's TMDB fallback. */
.poster-score-star {
  fill: #f5c518;
  stroke: none;
}

/* Phone-sized posters (three across): a little smaller, like Popcornhour's. */
@media (max-width: 767px) {
  .poster-score {
    top: -0.25rem;
    left: 0.375rem;
    padding: 0.125rem 0.375rem;
    font-size: 10px;
  }

  .poster-score-icon {
    width: 0.75rem;
    height: 0.75rem;
  }
}
</style>
