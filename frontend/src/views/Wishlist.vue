<template>
  <div class="container">
    <h1 class="mb-3">Wishlist</h1>
    
    <div v-if="loading" class="loading">Loading...</div>
    
    <div v-else-if="games.length === 0" class="empty">
      <h3>Your wishlist is empty</h3>
      <p>Add games you want to track or purchase</p>
      <router-link to="/prices" class="btn btn-secondary empty-cta">Browse Prices →</router-link>
    </div>

    <div v-else class="grid">
      <div v-for="game in games" :key="game.id" class="game-card" @click="markHeroPoster($event.currentTarget)">
        <!-- data-hero: this cover grows into the cover on the item's page (utils/viewTransitions.js) -->
        <div class="cover" :data-hero="`game:${game.id}`">
          <img
            v-if="coverSrc(game)"
            :src="coverSrc(game)"
            class="cover-image"
            loading="lazy"
            decoding="async"
            @error="markBroken(game.id)"
          />
          <span v-else>{{ coverEmoji(game.item_type) }}</span>
        </div>
        <PosterScore :scores="game.scores" />
        <PosterStatus :item="game" />
        <PosterTime :time-to-beat="game.time_to_beat" />
        <div class="info">
          <h3>{{ game.title }}</h3>
          <p class="text-muted">{{ game.platform_name }}</p>
          <p v-if="game.wishlist_max_price" class="max-price">
            Max: {{ money(game.wishlist_max_price) }}
          </p>
        </div>
        <router-link :to="`/game/${game.id}`" class="card-link"></router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useGameStore } from '../stores/useGameStore'
import { storeToRefs } from 'pinia'
import { money } from '../utils/money'
import { markHeroPoster } from '../utils/viewTransitions'
import PosterScore from '../components/PosterScore.vue'
import PosterStatus from '../components/PosterStatus.vue'
import PosterTime from '../components/PosterTime.vue'
import { coverEmoji, makeFallbackCoverDataUrl, needsAutoCover } from '../utils/coverFallback'

const store = useGameStore()
const { wishlist: games, loading } = storeToRefs(store)

const brokenCoverIds = ref({})

function markBroken(id) {
  brokenCoverIds.value[id] = true
}

function coverSrc(game) {
  if (!game) return null
  if (game.cover_url && !brokenCoverIds.value[game.id]) return game.cover_url
  if (needsAutoCover(game.item_type)) return makeFallbackCoverDataUrl(game)
  return null
}

onMounted(() => store.load())
</script>

<style scoped>
.game-card {
  background: var(--bg-light);
  border-radius: 0.75rem;
  /* Not clipped: the score badge (PosterScore) sits a little above the poster's top edge, like Popcornhour's.
     The cover clips itself instead (below). */
  border: 1px solid var(--border);
  position: relative;
  transition: transform 0.3s cubic-bezier(0.22, 1, 0.36, 1);
}

/* Only where there is a real pointer: on a phone :hover sticks after a tap. */
@media (hover: hover) {
  .game-card:hover {
    transform: translateY(-4px);
  }
}

.game-card:active {
  transform: scale(0.98);
}

.cover {
  aspect-ratio: 3/4;
  /* The card's rounded top corners, now that the card itself doesn't clip. */
  border-top-left-radius: inherit;
  border-top-right-radius: inherit;
  background: var(--bg);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 4rem;
  overflow: hidden;
}

.cover-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.info {
  padding: 1rem;
}

.max-price {
  color: var(--warning);
  font-weight: bold;
  margin-top: 0.5rem;
}

.card-link {
  position: absolute;
  inset: 0;
}

.empty-cta {
  margin-top: 0.75rem;
}

/* 3-wide posters on mobile: compact card info */
@media (max-width: 639px) {
  .game-card { border-radius: 0.625rem; }
  .cover { font-size: 2.25rem; }
  .info { padding: 0.4rem 0.5rem 0.5rem; }
  .info h3 {
    font-size: 0.75rem;
    margin-bottom: 0.1rem;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .info .text-muted {
    font-size: 0.65rem;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .max-price { font-size: 0.75rem; margin-top: 0.2rem; }
}
</style>
