<template>
  <div id="app" class="app-layout" :class="{ 'no-bottom-nav': !showBottomNav }">
    <NotificationStack />

    <!-- Desktop Sidebar -->
    <aside class="desktop-sidebar" :class="{ 'collapsed': collapsed }">
      <div class="sidebar-top">
        <button class="collapse-btn" @click="toggleSidebar" :title="collapsed ? 'Expand Sidebar' : 'Collapse Sidebar'">
          <svg v-if="collapsed" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="13 17 18 12 13 7"></polyline><polyline points="6 17 11 12 6 7"></polyline></svg>
          <svg v-else width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="11 17 6 12 11 7"></polyline><polyline points="18 17 13 12 18 7"></polyline></svg>
        </button>
      </div>

      <nav class="sidebar-nav">
        <router-link
          v-for="n in nav"
          :key="n.to"
          :to="n.to"
          active-class=""
          exact-active-class=""
          :class="{ active: isActive(n.to) }"
          :title="n.label"
        >
          <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
            <path v-for="d in n.icon" :key="d" :d="d" />
            <circle v-if="n.circle" :cx="n.circle[0]" :cy="n.circle[1]" :r="n.circle[2]" />
          </svg>
          <span v-show="!collapsed">{{ n.label }}</span>
        </router-link>
      </nav>
    </aside>

    <main class="main-content">
      <!-- An item's page reads its item once, as it opens, so one item to another (More like this) opens it afresh. -->
      <router-view v-slot="{ Component, route: current }">
        <component :is="Component" :key="current.path.startsWith('/game/') ? current.path : current.matched[0]?.path" />
      </router-view>
    </main>

    <!-- Floating add button, bottom right (same look as disc-vault-keeper's). Hidden on the add/edit form and on an
         item's page, which have their own actions. -->
    <router-link v-if="showAddFab" to="/add" class="add-fab" aria-label="Add an item" title="Add an item">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M5 12h14" />
        <path d="M12 5v14" />
      </svg>
    </router-link>

    <!-- Phones: Popcornhour's bottom bar. A round bar floating above the bottom of the screen, inset from its sides; the
         current tab opens into a highlighted pill with its name, the others are icons. Not on an item's page, which has
         its own Back pill (as on Popcornhour's movie and show pages). -->
    <nav v-if="showBottomNav" class="mobile-nav" aria-label="Main navigation">
      <router-link
        v-for="n in bottomNav"
        :key="n.to"
        :to="n.to"
        active-class=""
        exact-active-class=""
        class="tab"
        :class="{ 'nav-active': isActive(n.to) }"
        :aria-label="n.label"
        :aria-current="isActive(n.to) ? 'page' : undefined"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path v-for="d in n.icon" :key="d" :d="d" />
          <circle v-if="n.circle" :cx="n.circle[0]" :cy="n.circle[1]" :r="n.circle[2]" />
        </svg>
        <!-- Always there, just 0 wide when not current, so the pill glides open and shut. -->
        <span class="tab-label" aria-hidden="true"><span>{{ n.label }}</span></span>
      </router-link>
    </nav>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import NotificationStack from './components/NotificationStack.vue'

// Lucide icons (house, search, library, bookmark, chart-column, tag, settings), as stroked paths.
const ICONS = {
  home: [
    'M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8',
    'M3 10a2 2 0 0 1 .709-1.528l7-5.999a2 2 0 0 1 2.582 0l7 5.999A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z',
  ],
  search: ['m21 21-4.34-4.34'],
  collection: ['m16 6 4 14', 'M12 6v14', 'M8 8v12', 'M4 4v16'],
  wishlist: ['m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z'],
  stats: ['M3 3v16a2 2 0 0 0 2 2h16', 'M18 17V9', 'M13 17V5', 'M8 17v-3'],
  prices: [
    'M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z',
    'M7.5 7.5h.01',
  ],
  settings: [
    'M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z',
  ],
}

// Every page in the menu; the desktop sidebar lists all of them. Settings (/more) also holds Stats, Prices and the
// other tools.
const nav = [
  { to: '/', label: 'Home', icon: ICONS.home },
  { to: '/search', label: 'Search', icon: ICONS.search, circle: [11, 11, 8] },
  { to: '/library', label: 'Collection', icon: ICONS.collection },
  { to: '/wishlist', label: 'Wishlist', icon: ICONS.wishlist },
  { to: '/stats', label: 'Stats', icon: ICONS.stats },
  { to: '/prices', label: 'Prices', icon: ICONS.prices },
  { to: '/more', label: 'Settings', icon: ICONS.settings, circle: [12, 12, 3] },
]
// The phone's bottom bar: Stats and Prices are in Settings instead.
const bottomNav = nav.filter(n => n.to !== '/stats' && n.to !== '/prices')

const route = useRoute()

/** Whether a menu entry is lit up for this page. Collection covers the platforms page and the item list it opens;
 *  Settings covers the pages it opens (Import, Lots, the app's own settings). */
function isActive(to) {
  const path = route.path
  if (to === '/') return path === '/'
  if (to === '/library') return path === '/library' || path === '/collection'
  if (to === '/more') return ['/more', '/import', '/lots'].includes(path) || path.startsWith('/settings/')
  return path === to || path.startsWith(`${to}/`)
}

// Not on Search either: its results have their own add and wishlist buttons, and on a phone the button would float
// over them just above the keyboard.
// A game's page (an item, or a game from IGDB) has its own add or edit buttons.
const isGamePage = computed(() => route.path.startsWith('/game/') || route.path.startsWith('/igdb/'))

const showAddFab = computed(() =>
  route.path !== '/add' && route.path !== '/search' && !route.path.startsWith('/edit/') && !isGamePage.value
)

// The phone's bottom bar gets out of the way on a game's page (Popcornhour hides it on a movie or show).
const showBottomNav = computed(() => !isGamePage.value)

const collapsed = ref(false)

onMounted(() => {
  const saved = localStorage.getItem('collectabase_sidebar_collapsed')
  if (saved === 'true') {
    collapsed.value = true
  }
})

function toggleSidebar() {
  collapsed.value = !collapsed.value
  localStorage.setItem('collectabase_sidebar_collapsed', String(collapsed.value))
}
</script>

<style scoped>
/* ── Desktop Layout ── */
/* See-through, as Popcornhour's app box: the page colour comes from <body>, and the soft glow of the accent colour
   behind it (style.css, body::before) shows through. A solid fill here hid that glow on every page. */
.app-layout {
  display: flex;
  min-height: 100vh;
}

.desktop-sidebar {
  width: 260px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--bg-light);
  border-right: 1px solid var(--glass-border);
  position: sticky;
  top: 0;
  height: 100vh;
  padding: 1.5rem;
  z-index: 100;
  transition: width 0.3s cubic-bezier(0.4, 0, 0.2, 1), padding 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}

.desktop-sidebar.collapsed {
  width: 80px;
  padding: 1.5rem 0.75rem;
}

.sidebar-top {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  margin-bottom: 2.5rem;
}

.desktop-sidebar.collapsed .sidebar-top {
  flex-direction: column;
  gap: 1.5rem;
  margin-bottom: 1.5rem;
}

.collapse-btn {
  background: transparent;
  border: none;
  color: var(--text-muted);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0.25rem;
  border-radius: 0.35rem;
  transition: color 0.2s, background 0.2s;
}

.collapse-btn:hover {
  color: var(--text);
  background: rgba(255, 255, 255, 0.1);
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  flex: 1;
}

.sidebar-nav a {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.875rem 1rem;
  border-radius: 0.75rem;
  color: var(--text-muted);
  text-decoration: none;
  font-weight: 600;
  font-size: 1rem;
  transition: all 0.2s ease;
  border: 1px solid transparent;
  white-space: nowrap;
}

.desktop-sidebar.collapsed .sidebar-nav a {
  justify-content: center;
  padding: 0.875rem 0;
}

.sidebar-nav a:hover {
  background: rgba(255, 255, 255, 0.05);
  color: var(--text);
}

.sidebar-nav a.active {
  background: linear-gradient(135deg, rgba(139, 92, 246, 0.15), rgba(139, 92, 246, 0.05));
  border-color: rgba(139, 92, 246, 0.3);
  color: var(--primary);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
}

.nav-icon {
  width: 1.25rem;
  height: 1.25rem;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.main-content {
  flex: 1;
  min-width: 0; /* Prevents flex children from overflowing */
  /* Nothing may make the page wider than the screen: on a phone that widens the whole page, and the bottom bar and
     the add button were pushed off its right edge. (clip, not hidden, so sticky bars inside still stick.) */
  overflow-x: clip;
  display: flex;
  flex-direction: column;
}

/* Floating add button: a round gradient button with a soft glow and a faint white ring, as in disc-vault-keeper. It
   takes the accent theme's colours (primary into primary-dark). */
.add-fab {
  position: fixed;
  right: 1.25rem;
  bottom: max(1.25rem, env(safe-area-inset-bottom));
  z-index: 110;
  display: grid;
  place-items: center;
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: linear-gradient(to bottom right, var(--primary), var(--primary-dark));
  color: #fff;
  box-shadow:
    0 0 0 1px rgba(255, 255, 255, 0.2),
    0 20px 60px -20px color-mix(in srgb, var(--primary) 45%, transparent),
    0 8px 24px -8px color-mix(in srgb, var(--primary) 55%, transparent);
  transition: transform 0.15s ease, filter 0.15s ease;
  -webkit-tap-highlight-color: transparent;
}

.add-fab svg {
  width: 24px;
  height: 24px;
}

.add-fab:hover {
  filter: brightness(1.08);
}

.add-fab:active {
  transform: scale(0.95);
}

/* ── Mobile Layout ── */
.mobile-nav {
  display: none;
}

/* ── Responsive breakpoints ── */
@media (max-width: 768px) {
  /* The page scrolls inside this box, exactly one screen tall, rather than the browser window (utils/scrollBox.js):
     then the phone's address bar never slides away and back, which resized the screen and made the floating bottom bar
     jump while scrolling. */
  .app-layout {
    height: 100dvh;
    min-height: 0;
    overflow-y: auto;
    overscroll-behavior-y: contain;
    flex-direction: column;
    /* How far the bottom bar floats above the bottom of the screen (Popcornhour's), clear of a phone's home bar. */
    --nav-bottom: max(2.5rem, env(safe-area-inset-bottom));
  }

  .desktop-sidebar {
    display: none;
  }

  .main-content {
    /* No top bar on phones any more, so keep the page clear of the notch / status bar itself. */
    padding-top: env(safe-area-inset-top);
    /* Room for the floating bottom bar plus the add button above it. */
    padding-bottom: calc(var(--nav-bottom) + 64px + 56px + 2rem);
  }

  /* An item's page: no bottom bar (and no add button), so only clear the home bar. Toasts drop to the bottom too. */
  .app-layout.no-bottom-nav {
    --toast-bottom: max(1rem, env(safe-area-inset-bottom));
  }

  .no-bottom-nav .main-content {
    padding-bottom: calc(2rem + env(safe-area-inset-bottom));
  }

  .add-fab {
    bottom: calc(var(--nav-bottom) + 64px + 1rem);
    right: 1rem;
  }

  .mobile-nav {
    display: flex;
    align-items: center;
    justify-content: space-between;
    position: fixed;
    /* Its own graphics layer, so it is not repainted (or nudged) while the page scrolls underneath it and the phone
       browser's address bar slides away and back. */
    transform: translateZ(0);
    will-change: transform;
    left: 0.75rem;
    right: 0.75rem;
    bottom: var(--nav-bottom);
    padding: 0.5rem;
    border-radius: 9999px;
    border: 1px solid rgba(255, 255, 255, 0.15);
    background: color-mix(in srgb, var(--bg) 90%, transparent);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.5);
    z-index: 100;
  }

  /* The current tab opens into a pill with its name (padding, colour and the name's width all ease), so it glides
     across instead of jumping. */
  .mobile-nav .tab {
    display: flex;
    align-items: center;
    justify-content: center;
    height: 48px;
    padding: 0 0.75rem;
    border-radius: 9999px;
    color: var(--text-muted);
    text-decoration: none;
    transition:
      background-color 0.3s cubic-bezier(0.22, 1, 0.36, 1),
      color 0.3s cubic-bezier(0.22, 1, 0.36, 1),
      padding 0.3s cubic-bezier(0.22, 1, 0.36, 1);
    -webkit-tap-highlight-color: transparent;
  }

  .mobile-nav .tab:active:not(.nav-active) {
    background: rgba(255, 255, 255, 0.1);
  }

  .mobile-nav .tab svg {
    width: 24px;
    height: 24px;
    flex-shrink: 0;
    fill: none;
    stroke: currentColor;
    stroke-width: 2;
    stroke-linecap: round;
    stroke-linejoin: round;
  }

  .mobile-nav .tab.nav-active {
    padding: 0 1rem;
    background: color-mix(in srgb, var(--primary) 20%, transparent);
    color: var(--primary);
  }

  .tab-label {
    display: grid;
    grid-template-columns: 0fr;
    margin-left: 0;
    opacity: 0;
    transition:
      grid-template-columns 0.3s cubic-bezier(0.22, 1, 0.36, 1),
      opacity 0.3s cubic-bezier(0.22, 1, 0.36, 1),
      margin 0.3s cubic-bezier(0.22, 1, 0.36, 1);
  }

  .tab-label > span {
    overflow: hidden;
    white-space: nowrap;
    font-size: 0.875rem;
    font-weight: 600;
  }

  .nav-active .tab-label {
    grid-template-columns: 1fr;
    margin-left: 0.5rem;
    opacity: 1;
  }
}

/* Very narrow phones: icons only. */
@media (max-width: 359px) {
  .tab-label {
    display: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .mobile-nav .tab,
  .tab-label {
    transition: none;
  }
}

/* During a page change (utils/viewTransitions.js) the bottom bar and the sidebar are lifted out of the page fade, so
   they stay put (style.css). A lifted-out element is drawn on its own with nothing behind it to blur, and the blur
   would show as a square box around it, so it is switched off for that moment (the bar is 90% solid anyway). */
:global(html[data-vt] .mobile-nav) {
  view-transition-name: mobile-nav;
  backdrop-filter: none;
  -webkit-backdrop-filter: none;
}
:global(html[data-vt] .desktop-sidebar) {
  view-transition-name: sidebar;
}
:global(html[data-vt] .add-fab) {
  view-transition-name: add-fab;
}
</style>
