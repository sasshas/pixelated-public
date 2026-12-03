<template>
  <router-link :to="platform.to" class="platform-card" :class="brandClass">
    <div class="platform-art" :class="{ photo: showPhoto }">
      <img
        v-if="showPhoto"
        :src="platform.image"
        alt=""
        class="platform-img"
        loading="lazy"
        decoding="async"
        @error="broken = true"
      />
      <!-- eslint-disable-next-line vue/no-v-html -- the app's own static icon markup (utils/platformIcons.js) -->
      <svg v-else class="platform-icon" viewBox="0 0 48 48" aria-hidden="true" v-html="platform.icon" />
    </div>
    <div class="platform-info">
      <h3 class="platform-name">{{ platform.name }}</h3>
      <p class="platform-meta">
        <span>{{ platform.count }} {{ platform.count === 1 ? 'item' : 'items' }}</span>
        <span v-if="platform.value" class="platform-value">{{ money(platform.value, { whole: true }) }}</span>
      </p>
    </div>
  </router-link>
</template>

<script setup>
import { computed, ref } from 'vue'
import { money } from '../utils/money'

const props = defineProps({
  /** { key, name, manufacturer, brand, icon, image, to, count, value } — built by views/Platforms.vue */
  platform: { type: Object, required: true },
  /** Settings -> Appearance -> Console photos: the console's photo where there is one, its icon otherwise. */
  photos: { type: Boolean, default: false },
})

const broken = ref(false)
const showPhoto = computed(() => props.photos && !!props.platform.image && !broken.value)

const BRANDS = { sony: 'brand-sony', microsoft: 'brand-microsoft', nintendo: 'brand-nintendo', sega: 'brand-sega' }
// The catalog knows the maker of the consoles it lists; for the rest, whatever the database says.
const brandClass = computed(() => BRANDS[String(props.platform.brand || props.platform.manufacturer || '').toLowerCase()] || '')
</script>

<style scoped>
/* The tile's colour: the maker's for the big four, the accent for everything else. */
.platform-card {
  --tint: var(--primary);
  display: flex;
  flex-direction: column;
  background: var(--bg-light);
  border: 1px solid var(--glass-border);
  border-radius: 1rem;
  overflow: hidden;
  color: var(--text);
  text-decoration: none;
  box-shadow: var(--glass-shadow);
  transition: transform 0.3s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.3s ease, border-color 0.3s ease;
}

.platform-card.brand-sony { --tint: #3b82f6; }
.platform-card.brand-microsoft { --tint: #22c55e; }
.platform-card.brand-nintendo { --tint: #ef4444; }
.platform-card.brand-sega { --tint: #38bdf8; }

/* Only where there is a real pointer: on a phone :hover sticks after a tap. */
@media (hover: hover) {
  .platform-card:hover {
    transform: translateY(-4px);
    border-color: color-mix(in srgb, var(--tint) 45%, var(--glass-border-hover));
    box-shadow: 0 16px 40px 0 rgba(0, 0, 0, 0.5), 0 0 24px -6px color-mix(in srgb, var(--tint) 45%, transparent);
  }
  .platform-card:hover .platform-icon {
    transform: scale(1.08);
  }
  .platform-card:hover .platform-img {
    transform: scale(1.05);
  }
}

.platform-card:active {
  transform: scale(0.98);
}

.platform-card:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}

/* A soft glow of the tint behind a white line icon. */
.platform-art {
  aspect-ratio: 16 / 10;
  display: flex;
  align-items: center;
  justify-content: center;
  background:
    radial-gradient(circle at 50% 45%, color-mix(in srgb, var(--tint) 38%, transparent) 0%, transparent 62%),
    linear-gradient(160deg, color-mix(in srgb, var(--tint) 16%, var(--menu-bg)), var(--menu-bg));
  border-bottom: 1px solid var(--glass-border);
  /* Also keeps a tall photo (the PS5's) from stretching the tile past its aspect ratio. */
  overflow: hidden;
}

/* The photos are product shots, many on white: a light tile lets them sit naturally, and multiply makes the white
   backgrounds melt into it. */
.platform-art.photo {
  background: radial-gradient(circle at 50% 40%, #ffffff 0%, #e6e6eb 80%);
}

.platform-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  padding: 0.875rem;
  mix-blend-mode: multiply;
  transition: transform 0.5s cubic-bezier(0.22, 1, 0.36, 1);
}

.platform-icon {
  width: 44%;
  height: auto;
  fill: none;
  stroke: rgba(255, 255, 255, 0.94);
  stroke-width: 1.6;
  stroke-linecap: round;
  stroke-linejoin: round;
  filter: drop-shadow(0 0 10px color-mix(in srgb, var(--tint) 55%, transparent));
  transition: transform 0.5s cubic-bezier(0.22, 1, 0.36, 1);
}

.platform-info {
  padding: 0.875rem 1rem 1rem;
}

.platform-name {
  font-size: 1rem;
  margin: 0 0 0.25rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.platform-meta {
  display: flex;
  justify-content: space-between;
  gap: 0.5rem;
  margin: 0;
  font-size: 0.85rem;
  color: var(--text-muted);
}

.platform-value {
  color: var(--success);
  font-weight: 700;
}

/* Three across on a phone: smaller type, and the value under the count so neither is cut off. */
@media (max-width: 639px) {
  .platform-card { border-radius: 0.75rem; }
  .platform-art { aspect-ratio: 1 / 1; }
  .platform-icon { width: 56%; stroke-width: 1.8; }
  .platform-img { padding: 0.4rem; }
  .platform-info { padding: 0.45rem 0.55rem 0.55rem; }
  .platform-name {
    font-size: 0.78rem;
    line-height: 1.25;
    margin-bottom: 0.15rem;
    white-space: normal;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
  }
  .platform-meta { flex-direction: column; gap: 0; font-size: 0.7rem; line-height: 1.35; }
}
</style>
