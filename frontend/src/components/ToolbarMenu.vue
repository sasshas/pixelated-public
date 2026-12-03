<template>
  <div ref="anchorEl" class="tb-menu">
    <button
      type="button"
      class="tb-pill"
      :class="{ on: highlighted }"
      :title="title"
      :aria-label="ariaLabel"
      aria-haspopup="menu"
      :aria-expanded="open"
      @click="toggle"
    >
      <svg v-if="buttonIcon" viewBox="0 0 24 24" aria-hidden="true"><path :d="buttonIcon" /></svg>
      <span class="tb-menu-label">{{ label ?? active?.label }}</span>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="trailing" /></svg>
    </button>
    <!-- Drawn on <body>, not inside the bar: on a phone the sticky bar clips everything outside its own box (the
         fold-away animation), which would cut the menu off below the button. -->
    <Teleport to="body">
      <div v-if="open" ref="menuEl" class="tb-menu-list" role="menu" :style="pos">
        <template v-for="o in options" :key="o.section ? `section:${o.section}` : o.separator ? `sep:${o.separator}` : o.value">
          <div v-if="o.section" class="tb-menu-heading" role="presentation">{{ o.section }}</div>
          <div v-else-if="o.separator" class="tb-menu-sep" role="separator" />
          <button
            v-else
            type="button"
            :role="activeValues ? 'menuitemcheckbox' : 'menuitemradio'"
            class="tb-menu-item"
            :class="{ active: isActive(o.value) }"
            :aria-checked="isActive(o.value)"
            @click="pick(o.value)"
          >
            <svg v-if="o.icon" viewBox="0 0 24 24" aria-hidden="true"><path :d="o.icon" /></svg>
            {{ o.label }}
          </button>
        </template>
        <template v-if="direction">
          <div class="tb-menu-sep" />
          <button type="button" role="menuitem" class="tb-menu-item" @click="flip">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="direction === 'desc' ? ARROW_DOWN : ARROW_UP" /></svg>
            {{ direction === 'desc' ? 'Descending' : 'Ascending' }}
          </button>
        </template>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { onPageScroll } from '../utils/scrollBox'

/**
 * A toolbar's drop-down pill, as Popcornhour's Sort: a small round pill showing the current choice, opening a menu of
 * the choices under it. With `direction` ('asc' / 'desc') the pill ends in that arrow and the menu ends in a
 * Descending / Ascending switch; without it the pill ends in a chevron.
 *  - options: [{ value, label, icon? }] (icon: one Lucide path), and among them { section: 'Heading' } for a small
 *    heading over the options after it, or { separator: 'any unique name' } for a line
 *  - activeValues: the picked values, when more than one can be (a filter); the parent toggles them on pick
 *  - highlighted: the pill drawn in the accent colour (a filter that's on)
 *  - label: the pill's text, when it should not just be the picked option's name
 *  - icon: the pill's leading icon, when the picked option has none of its own
 * Emits update:modelValue with the picked value, and flip when the direction switch is tapped.
 */
const props = defineProps({
  options: { type: Array, required: true },
  modelValue: { type: [String, Number], default: '' },
  direction: { type: String, default: '' },
  label: { type: String, default: undefined },
  icon: { type: String, default: '' },
  title: { type: String, default: undefined },
  ariaLabel: { type: String, default: undefined },
  activeValues: { type: Array, default: null },
  highlighted: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue', 'flip'])

const ARROW_DOWN = 'M12 5v14M19 12l-7 7-7-7'
const ARROW_UP = 'M12 19V5M5 12l7-7 7 7'
const CHEVRON = 'm6 9 6 6 6-6'

const active = computed(() => props.options.find(o => !o.section && !o.separator && o.value === props.modelValue))
const isActive = (value) => (props.activeValues ? props.activeValues.includes(value) : value === props.modelValue)
const buttonIcon = computed(() => active.value?.icon || props.icon)
const trailing = computed(() => {
  if (props.direction === 'desc') return ARROW_DOWN
  if (props.direction === 'asc') return ARROW_UP
  return CHEVRON
})

const open = ref(false)
const anchorEl = ref(null)
const menuEl = ref(null)
const pos = ref({})
const MENU_WIDTH = 224 // 14rem, as in the CSS

function toggle() {
  if (open.value) {
    open.value = false
    return
  }
  // Fixed to the viewport, just under the pill: lined up with its right edge, or its left edge when there is no room
  // to the left (a pill near the left of a phone's screen).
  const r = anchorEl.value.getBoundingClientRect()
  const vw = document.documentElement.clientWidth
  const maxHeight = `${Math.max(160, window.innerHeight - r.bottom - 24)}px`
  pos.value = r.right - MENU_WIDTH >= 8
    ? { top: `${r.bottom + 8}px`, right: `${vw - r.right}px`, maxHeight }
    : { top: `${r.bottom + 8}px`, left: `${Math.max(8, r.left)}px`, maxHeight }
  open.value = true
}

function pick(value) {
  open.value = false
  emit('update:modelValue', value)
}

function flip() {
  open.value = false
  emit('flip')
}

function onDocPointer(e) {
  if (!open.value) return
  if (anchorEl.value?.contains(e.target) || menuEl.value?.contains(e.target)) return
  open.value = false
}
function onDocKey(e) {
  if (e.key === 'Escape') open.value = false
}
// The menu is fixed in place, so it would drift away from the pill (or outlive the bar folding away) when the page
// scrolls. Scrolling the menu's own list (a long one) leaves it open.
function onScroll(e) {
  if (open.value && !menuEl.value?.contains(e.target)) open.value = false
}
function close() {
  open.value = false
}

let stopScroll = null
onMounted(() => {
  document.addEventListener('pointerdown', onDocPointer)
  document.addEventListener('keydown', onDocKey)
  stopScroll = onPageScroll(onScroll)
  window.addEventListener('resize', close)
})
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onDocPointer)
  document.removeEventListener('keydown', onDocKey)
  stopScroll?.()
  window.removeEventListener('resize', close)
})
</script>

<style scoped>
.tb-menu {
  position: relative;
  flex-shrink: 0;
  min-width: 0;
}

.tb-menu .tb-pill {
  max-width: 100%;
}

.tb-menu-label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.tb-menu-list {
  position: fixed; /* top, left/right and max-height set from the pill when it opens */
  z-index: 200;
  width: 14rem;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 0.25rem;
  border-radius: 0.75rem;
  border: 1px solid var(--glass-border-hover);
  background: color-mix(in srgb, var(--menu-bg) 92%, transparent);
  backdrop-filter: blur(24px) saturate(160%);
  -webkit-backdrop-filter: blur(24px) saturate(160%);
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.5);
}

.tb-menu-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  width: 100%;
  padding: 0.45rem 0.6rem;
  border: 0;
  border-radius: 0.5rem;
  background: transparent;
  color: var(--text);
  font: inherit;
  font-size: 0.875rem;
  text-align: left;
  cursor: pointer;
}

.tb-menu-item:hover {
  background: rgba(255, 255, 255, 0.06);
}

.tb-menu-item.active {
  background: color-mix(in srgb, var(--primary) 15%, transparent);
  color: var(--primary);
}

.tb-menu-heading {
  padding: 0.5rem 0.6rem 0.25rem;
  font-size: 0.7rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--text-muted);
}

.tb-menu .tb-pill.on {
  border-color: color-mix(in srgb, var(--primary) 60%, transparent);
  background: color-mix(in srgb, var(--primary) 15%, transparent);
  color: var(--primary);
}

.tb-menu-sep {
  height: 1px;
  margin: 0.25rem -0.25rem;
  background: var(--glass-border);
}

svg {
  width: 1rem;
  height: 1rem;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.tb-pill svg {
  width: 0.875rem;
  height: 0.875rem;
}
</style>
