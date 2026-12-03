<template>
  <div ref="triggerEl" class="am-anchor">
  <!-- The button is the page's own (so the page's styles reach it); it calls toggle and shows open. -->
  <slot name="trigger" :toggle="toggle" :open="open" />
  <!-- Drawn on <body>: the page's hero is its own layer, which would keep the sheet under the phone's tab bar. -->
  <Teleport to="body">
    <Transition name="am-fade">
      <div v-if="open && sheet" class="am-backdrop" @click="close" />
    </Transition>
    <Transition :name="sheet ? 'am-sheet' : 'am-pop'">
      <div
        v-if="open"
        ref="panelEl"
        class="am-panel"
        :class="{ 'am-is-sheet': sheet }"
        role="menu"
        :aria-label="label"
        :style="sheet ? undefined : pos"
        @click="onPanelClick"
      >
        <div v-if="sheet" class="am-grab" aria-hidden="true" />
        <slot />
      </div>
    </Transition>
  </Teleport>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { onPageScroll } from '../utils/scrollBox'

/**
 * A menu of actions: a glass panel under its button on larger screens, and a sheet sliding up from the bottom on a
 * phone, as in iOS. The button goes in the `trigger` slot ({ toggle, open }); the items go in the default slot, as
 * buttons or links with these classes:
 *  - am-item (add am-danger for a destructive one); an <svg> first in it is its icon, and an am-ext span ends a link
 *    that leaves the app
 *  - am-section: a small heading over a group
 *  - am-sep: a line between groups
 * Tapping an item closes the menu.
 */
defineProps({
  label: { type: String, default: 'More actions' },
})

const PANEL_WIDTH = 256 // 16rem, as in the CSS
const SHEET_QUERY = '(max-width: 639px)'

const open = ref(false)
const sheet = ref(false)
const pos = ref({})
const triggerEl = ref(null)
const panelEl = ref(null)

function toggle() {
  if (open.value) return close()
  sheet.value = window.matchMedia(SHEET_QUERY).matches
  if (!sheet.value) {
    // Fixed to the screen just under the button, lined up with its right edge (or its left, near the left edge).
    const r = triggerEl.value.getBoundingClientRect()
    const vw = document.documentElement.clientWidth
    const maxHeight = `${Math.max(180, window.innerHeight - r.bottom - 20)}px`
    pos.value =
      r.right - PANEL_WIDTH >= 8
        ? { top: `${r.bottom + 8}px`, right: `${vw - r.right}px`, maxHeight }
        : { top: `${r.bottom + 8}px`, left: `${Math.max(8, r.left)}px`, maxHeight }
  }
  open.value = true
}

function close() {
  open.value = false
}

function onPanelClick(e) {
  if (e.target.closest?.('.am-item')) close()
}

function onDocPointer(e) {
  if (!open.value) return
  if (triggerEl.value?.contains(e.target) || panelEl.value?.contains(e.target)) return
  close()
}

function onDocKey(e) {
  if (e.key === 'Escape' && open.value) close()
}

// The panel is fixed in place, so it would drift away from its button as the page scrolls. Scrolling inside a long
// menu leaves it open.
function onScroll(e) {
  if (open.value && !panelEl.value?.contains(e.target)) close()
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

defineExpose({ close })
</script>

<style scoped>
.am-anchor {
  display: inline-flex;
}

.am-panel {
  position: fixed; /* top, left/right and max-height set from the button when it opens */
  z-index: 200;
  width: 16rem;
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: 0.35rem;
  overflow-y: auto;
  overscroll-behavior: contain;
  border-radius: 1rem;
  border: 1px solid var(--glass-border-hover);
  background: color-mix(in srgb, var(--menu-bg) 92%, transparent);
  -webkit-backdrop-filter: blur(24px) saturate(160%);
  backdrop-filter: blur(24px) saturate(160%);
  box-shadow: 0 18px 48px rgba(0, 0, 0, 0.55);
  transform-origin: top right;
}

/* Phones: a sheet floating just above the bottom of the screen, over a dimmed page. */
.am-panel.am-is-sheet {
  z-index: 260;
  left: 0.5rem;
  right: 0.5rem;
  bottom: max(0.5rem, env(safe-area-inset-bottom));
  width: auto;
  max-height: 80vh;
  padding: 0.4rem 0.5rem 0.6rem;
  border-radius: 1.75rem;
}

.am-grab {
  flex-shrink: 0;
  width: 2.25rem;
  height: 5px;
  margin: 0.2rem auto 0.4rem;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.22);
}

.am-backdrop {
  position: fixed;
  inset: 0;
  z-index: 250;
  background: rgba(0, 0, 0, 0.5);
  -webkit-backdrop-filter: blur(3px);
  backdrop-filter: blur(3px);
  touch-action: none;
}

/* ── Items (the slot's content) ── */
.am-panel :slotted(.am-item) {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  padding: 0.55rem 0.7rem;
  border: 0;
  border-radius: 0.6rem;
  background: transparent;
  color: var(--text);
  font: inherit;
  font-size: 0.875rem;
  font-weight: 500;
  text-align: left;
  text-decoration: none;
  cursor: pointer;
  transition: background-color 0.12s ease;
}

.am-is-sheet :slotted(.am-item) {
  padding: 0.8rem 0.9rem;
  font-size: 1rem;
  border-radius: 0.9rem;
}

.am-panel :slotted(.am-item:hover:not(:disabled)),
.am-panel :slotted(.am-item:focus-visible) {
  background: rgba(255, 255, 255, 0.07);
  outline: none;
}

.am-panel :slotted(.am-item:active:not(:disabled)) {
  background: rgba(255, 255, 255, 0.11);
}

.am-panel :slotted(.am-item:disabled) {
  opacity: 0.6;
  cursor: default;
}

.am-panel :slotted(.am-item svg) {
  flex-shrink: 0;
  width: 1.1rem;
  height: 1.1rem;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.9;
  stroke-linecap: round;
  stroke-linejoin: round;
  color: var(--text-muted);
}

.am-is-sheet :slotted(.am-item svg) {
  width: 1.25rem;
  height: 1.25rem;
}

.am-panel :slotted(.am-item.am-danger),
.am-panel :slotted(.am-item.am-danger svg) {
  color: var(--error);
}

.am-panel :slotted(.am-ext) {
  margin-left: auto;
  color: var(--text-muted);
  opacity: 0.7;
}

.am-panel :slotted(.am-ext svg) {
  width: 0.85rem;
  height: 0.85rem;
}

.am-panel :slotted(.am-section) {
  padding: 0.55rem 0.7rem 0.25rem;
  font-size: 0.66rem;
  font-weight: 600;
  letter-spacing: 0.09em;
  text-transform: uppercase;
  color: var(--text-muted);
}

.am-is-sheet :slotted(.am-section) {
  padding: 0.6rem 0.9rem 0.3rem;
}

.am-panel :slotted(.am-sep) {
  flex-shrink: 0;
  height: 1px;
  margin: 0.3rem 0.5rem;
  background: var(--glass-border);
}

.am-panel :slotted(.am-spin) {
  animation: am-spin 0.9s linear infinite;
}

@keyframes am-spin {
  to {
    transform: rotate(360deg);
  }
}

/* ── Motion ── */
.am-pop-enter-active {
  transition: opacity 0.16s ease, transform 0.18s cubic-bezier(0.2, 0.9, 0.3, 1.2);
}
.am-pop-leave-active {
  transition: opacity 0.12s ease, transform 0.12s ease;
}
.am-pop-enter-from,
.am-pop-leave-to {
  opacity: 0;
  transform: scale(0.94) translateY(-4px);
}

.am-sheet-enter-active {
  transition: transform 0.36s cubic-bezier(0.32, 0.72, 0, 1);
}
.am-sheet-leave-active {
  transition: transform 0.24s cubic-bezier(0.32, 0.72, 0, 1);
}
.am-sheet-enter-from,
.am-sheet-leave-to {
  transform: translateY(calc(100% + 1rem));
}

.am-fade-enter-active,
.am-fade-leave-active {
  transition: opacity 0.24s ease;
}
.am-fade-enter-from,
.am-fade-leave-to {
  opacity: 0;
}

@media (prefers-reduced-motion: reduce) {
  .am-pop-enter-active,
  .am-pop-leave-active,
  .am-sheet-enter-active,
  .am-sheet-leave-active {
    transition: opacity 0.15s ease;
  }
  .am-sheet-enter-from,
  .am-sheet-leave-to,
  .am-pop-enter-from,
  .am-pop-leave-to {
    transform: none;
    opacity: 0;
  }
}
</style>

<style>
/* Liquid glass on (style.css): clear glass with a sheen, as the page's other menus. */
:root[data-glass] .am-panel {
  background-color: rgba(40, 40, 52, 0.6);
  background-image: var(--glass-sheen);
  -webkit-backdrop-filter: blur(28px) saturate(190%);
  backdrop-filter: blur(28px) saturate(190%);
  border-color: rgba(255, 255, 255, 0.2);
}
</style>
