import { createApp } from 'vue'
import { createPinia } from 'pinia'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import './style.css'
import { applyUiPrefs, loadUiPrefs } from './utils/uiPreferences'
import { installViewTransitions } from './utils/viewTransitions'
import { onPageScroll, scrollBox } from './utils/scrollBox'

// Views
import Home from './views/Home.vue'
import Search from './views/Search.vue'
import Platforms from './views/Platforms.vue'
import GamesList from './views/GamesList.vue'
import GameDetail from './views/GameDetail.vue'
import IgdbGame from './views/IgdbGame.vue'
import AddGame from './views/AddGame.vue'
import Wishlist from './views/Wishlist.vue'
import Import from './views/Import.vue'
import Stats from './views/Stats.vue'
import Settings from './views/Settings.vue'
import PriceBrowser from './views/PriceBrowser.vue'
import MoreMenu from './views/MoreMenu.vue'
import LotsView from './views/LotsView.vue'
import PlayNext from './views/PlayNext.vue'

const routes = [
  // Home: trending games. The collection starts at its platforms (/library), which open the item list.
  { path: '/', component: Home },
  // Your items and every game on IGDB (?q= keeps the search).
  { path: '/search', component: Search },
  { path: '/library', component: Platforms },
  { path: '/collection', component: GamesList },
  // The Play Next queue (backlog games picked from a game's Status button), as a list you drag into order.
  { path: '/play-next', component: PlayNext },
  { path: '/game/:id', component: GameDetail, props: true },
  // A game not in the collection, from IGDB (opened from Search and Home), with Add to collection / wishlist.
  { path: '/igdb/:igdbId', component: IgdbGame, props: true },
  { path: '/add', component: AddGame },
  { path: '/edit/:id', component: AddGame },
  { path: '/wishlist', component: Wishlist },
  { path: '/import', component: Import },
  { path: '/stats', component: Stats },
  { path: '/prices', component: PriceBrowser },
  // The app's own settings: one page per section (utils/settingsSections.js), each a row in the Settings menu (/more).
  { path: '/settings', redirect: '/more' },
  { path: '/settings/:section', component: Settings, props: true },
  { path: '/lots', component: LotsView },
  { path: '/more', component: MoreMenu },
]

// On a phone the page scrolls inside the app's box, not the window (utils/scrollBox.js), and the router only remembers
// the window's scroll position. So the box's position is remembered here for each history entry (vue-router numbers
// them in history.state.position), as it scrolls, and put back on Back / Forward.
const boxScroll = new Map()
onPageScroll(() => {
  const box = scrollBox()
  const entry = window.history.state?.position
  if (box && typeof entry === 'number') boxScroll.set(entry, box.scrollTop)
})

const router = createRouter({
  history: createWebHistory(),
  routes,
  // Back / Forward returns to where you were (so a cover can shrink back into its card); a new page starts at the
  // top. Instantly, not smooth: a page change is animated already (viewTransitions.js), and a smooth scroll during it
  // fought the animation and made the new page slide.
  scrollBehavior(to, from, savedPosition) {
    const box = scrollBox()
    if (box) {
      if (to.path === from.path) return false
      // savedPosition is only set on Back / Forward; the history entry is already the one being returned to.
      const entry = window.history.state?.position
      box.scrollTop = savedPosition ? boxScroll.get(entry) ?? 0 : 0
      return false
    }
    if (savedPosition) return savedPosition
    if (to.path === from.path) return false
    return { top: 0 }
  }
})

installViewTransitions(router)

applyUiPrefs(loadUiPrefs())

const pinia = createPinia()
const app = createApp(App)
app.use(pinia)
app.use(router)
app.mount('#app')

if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js')
      .then(() => console.log('SW registered'))
      .catch(err => console.log('SW failed:', err))
  })
}
