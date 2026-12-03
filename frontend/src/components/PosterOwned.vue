<template>
  <!-- Top right of a poster for a game you already have: Popcornhour's watchlist / watched badge, a small circle with
       the icon and a light ring, poking a little above the poster's top edge. On your wishlist is its gold bookmark;
       in your collection the Collection tab's icon in the theme colour (not a tick, which on a collection poster means
       Completed). Like PosterScore it sits beside the cover, not inside it, so it isn't clipped by the cover or
       carried along when the cover grows into the item's page. Clicks go through to the card. -->
  <span
    v-if="owned"
    class="poster-owned"
    :class="{ wishlist: owned.is_wishlist }"
    role="img"
    :title="label"
    :aria-label="label"
  >
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path v-for="d in owned.is_wishlist ? BOOKMARK : LIBRARY" :key="d" :d="d" />
    </svg>
  </span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  /** Your item for this game (with is_wishlist), or null when you don't have it. */
  owned: { type: Object, default: null }
})

// Lucide's bookmark (the Wishlist tab's icon) and library (the Collection tab's).
const BOOKMARK = ['m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z']
const LIBRARY = ['m16 6 4 14', 'M12 6v14', 'M8 8v12', 'M4 4v16']

const label = computed(() => (props.owned?.is_wishlist ? 'On your wishlist' : 'In your collection'))
</script>

<style scoped>
/* Popcornhour's size-8 circle with a 2px ring in a lighter shade, -top-1.5 / right-2. */
.poster-owned {
  position: absolute;
  top: -0.375rem;
  right: 0.5rem;
  z-index: 2;
  width: 2rem;
  height: 2rem;
  display: grid;
  place-items: center;
  border-radius: 999px;
  border: 2px solid color-mix(in srgb, var(--primary) 35%, white);
  background: var(--primary);
  color: #fff;
  pointer-events: none;
}

.poster-owned.wishlist {
  background: #f59e0b;
  border-color: #fed7aa;
}

.poster-owned svg {
  width: 1rem;
  height: 1rem;
  fill: none;
  stroke: currentColor;
  stroke-width: 3;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.poster-owned.wishlist svg {
  fill: currentColor;
  stroke-width: 2;
}

/* Phone-sized posters: size-5 with a 1.5px ring, -top-1 / right-1.5. */
@media (max-width: 767px) {
  .poster-owned {
    top: -0.25rem;
    right: 0.375rem;
    width: 1.25rem;
    height: 1.25rem;
    border-width: 1.5px;
  }

  .poster-owned svg {
    width: 0.75rem;
    height: 0.75rem;
  }
}
</style>
