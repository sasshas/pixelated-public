<template>
  <!-- How a game plays, as chips: the ways to play (single player, couch and online co-op with their most players),
       then their features (split-screen, LAN, ...) and the perspective, quieter. `ghost`: three empty chips holding
       the row's place while it's looked up. -->
  <ul v-if="ghost" class="play-chips ghost" aria-hidden="true">
    <li v-for="n in 3" :key="n" class="play-chip"><span>Single player</span></li>
  </ul>
  <ul v-else-if="chips.length" class="play-chips">
    <li v-for="chip in chips" :key="chip.key" class="play-chip" :class="`play-chip-${chip.kind}`" :title="chip.title">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="chip.icon" /></svg>
      <span>{{ chip.label }}</span>
      <span v-if="chip.detail" class="play-chip-detail">{{ chip.detail }}</span>
    </li>
  </ul>
</template>

<script setup>
import { computed } from 'vue'
import { playModeChips } from '../utils/playModes'

const props = defineProps({
  /** Parsed play modes (utils/playModes.js parsePlayModes), or null. */
  modes: { type: Object, default: null },
  /** The game's genre names: first person + Shooter reads "First-person shooter". */
  genres: { type: Array, default: () => [] },
  ghost: { type: Boolean, default: false },
})

const chips = computed(() => playModeChips(props.modes, props.genres))
</script>

<style scoped>
.play-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.play-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.4rem 0.8rem;
  border-radius: 999px;
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
  color: var(--text);
  font-size: 0.85rem;
  font-weight: 600;
  line-height: 1.2;
}

.play-chip svg {
  width: 1rem;
  height: 1rem;
  flex-shrink: 0;
  fill: none;
  stroke: var(--primary);
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.play-chip-detail {
  font-weight: 500;
  color: var(--text-muted);
}

/* The features of the modes (split-screen, LAN, ...) and the perspective: quieter than the ways to play. */
.play-chip-feature,
.play-chip-view {
  font-weight: 500;
}

.play-chip-feature svg,
.play-chip-view svg {
  stroke: var(--text-muted);
}

.ghost .play-chip {
  animation: play-ghost-pulse 1.6s ease-in-out infinite;
}

.ghost .play-chip > * {
  visibility: hidden;
}

@keyframes play-ghost-pulse {
  50% {
    opacity: 0.45;
  }
}

@media (prefers-reduced-motion: reduce) {
  .ghost .play-chip {
    animation: none;
  }
}
</style>
