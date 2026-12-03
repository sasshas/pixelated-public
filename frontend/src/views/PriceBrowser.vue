<template>
  <div class="container">
    <h1>Price Browser</h1>

    <!-- Popcornhour's toolbar: the search pill, then the count with the platform and sort pills. -->
    <StickyControls class="tb">
      <div class="tb-search">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="8" /><path d="m21 21-4.3-4.3" /></svg>
        <input
          ref="searchRef"
          v-model="search"
          type="search"
          placeholder="Search games…"
          aria-label="Search games"
          @input="onSearchInput"
        />
        <button v-if="search" type="button" class="tb-search-clear" aria-label="Clear search" @click="clearSearch">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12" /></svg>
        </button>
      </div>
      <div class="tb-row">
        <span class="tb-count">{{ total.toLocaleString() }} {{ total === 1 ? 'entry' : 'entries' }}</span>
        <div class="tb-end">
          <ToolbarMenu
            :options="platformOptions"
            :model-value="selectedPlatform"
            :icon="GAMEPAD"
            title="Platform"
            :aria-label="`Platform: ${selectedPlatform || 'All platforms'}`"
            @update:model-value="pickPlatform"
          />
          <ToolbarMenu
            :options="SORT_OPTIONS"
            :model-value="sortField"
            :direction="sortOrder"
            title="Sort"
            :aria-label="`Sort: ${SORT_OPTIONS.find(o => o.value === sortField)?.label}, ${sortOrder === 'desc' ? 'descending' : 'ascending'}`"
            @update:model-value="pickSort"
            @flip="toggleOrder"
          />
        </div>
      </div>
    </StickyControls>

    <!-- The catalogue's own toolbar: when it was last updated, then what to scrape and the scrape actions, as pills. -->
    <div class="tb-row catalog-bar mb-3">
      <span v-if="lastScraped" class="tb-count">Last updated {{ lastScraped }}</span>
      <div class="tb-end scrape-controls">
        <ToolbarMenu
          v-model="scrapeTarget"
          :options="scrapeOptions"
          :icon="GAMEPAD"
          title="Platform to scrape"
          :aria-label="`Platform to scrape: ${scrapeOptions.find(o => o.value === scrapeTarget)?.label}`"
        />
        <button type="button" class="tb-pill" :disabled="scraping" @click="startScrape">
          <span v-if="scraping">Scraping…</span>
          <span v-else>{{ search.trim() ? 'Scrape this search' : 'Scrape prices' }}</span>
        </button>
        <button type="button" class="tb-pill" :disabled="scraping || enrichingLibrary" @click="startMassScrape">
          Mass scrape all
        </button>
        <button type="button" class="tb-pill" :disabled="scraping || enrichingLibrary" @click="startLibraryEnrich">
          <span v-if="enrichingLibrary">Enriching…</span>
          <span v-else>Enrich from library</span>
        </button>
        <button type="button" class="tb-pill tb-pill-danger" :disabled="scraping" @click="clearCatalog">
          Clear
        </button>
      </div>
    </div>
    <div v-if="linkedGameId" class="link-notice mb-3">
      Linked mode: selecting a row will write its prices to game #{{ linkedGameId }}.
    </div>

    <!-- Scrape progress message -->
	    <div v-if="scraping" class="scrape-notice mb-3">
	      Scraping PriceCharting catalog – this may take several minutes. You can keep using the app.
	    </div>
	    <div v-if="scrapeResult" class="scrape-result mb-3">
	      <span v-if="scrapeResult.library">
	        ✓ Library enrich finished
	      </span>
	      <span v-if="scrapeResult.targeted">
	        ✓ Targeted scrape for "{{ scrapeResult.query }}" finished
	        <span v-if="scrapeResult.error"> · {{ scrapeResult.error }}</span>
	      </span>
	      <span v-else-if="!scrapeResult.library">✓ Scrape finished for: {{ scrapeResult.platforms.join(', ') }}</span>
	      <span class="scrape-kpi">
	        <template v-if="scrapeResult.library">
	          scanned {{ (scrapeResult.scanned || 0).toLocaleString() }} ·
	          fetched {{ (scrapeResult.fetched || 0).toLocaleString() }} ·
	          failed {{ (scrapeResult.failed || 0).toLocaleString() }} ·
	          skipped {{ (scrapeResult.skipped_existing || 0).toLocaleString() }} ·
	        </template>
	        processed {{ (scrapeResult.scraped || 0).toLocaleString() }} ·
	        new {{ (scrapeResult.inserted || 0).toLocaleString() }} ·
	        changed {{ (scrapeResult.updated || 0).toLocaleString() }} ·
	        unchanged {{ (scrapeResult.unchanged || 0).toLocaleString() }}
	      </span>
    </div>
    <div v-if="selectedPlatform" class="filter-notice mb-3">
      Filter active: showing only platform "{{ selectedPlatform }}"
    </div>

    <div v-if="loading" class="loading">Loading catalog…</div>

    <div v-else-if="items.length === 0 && total === 0 && !search && !selectedPlatform" class="empty">
      <h3>Catalog is empty</h3>
      <p>Use "Scrape prices" to fetch the PriceCharting catalog for one or all platforms.</p>
    </div>

    <div v-else-if="items.length === 0" class="empty">
      <h3>No results found</h3>
      <p>Try a different search or platform filter.</p>
    </div>

    <template v-else>
      <!-- Price table -->
      <div class="table-wrap">
        <table class="price-table">
          <thead>
            <tr>
              <th class="col-title">Title</th>
              <th class="col-platform">Platform</th>
              <th class="col-price" @click="setSort('loose_aud')">
                Loose <span class="sort-indicator">{{ sortIndicator('loose_aud') }}</span>
              </th>
              <th class="col-price" @click="setSort('cib_aud')">
                CIB <span class="sort-indicator">{{ sortIndicator('cib_aud') }}</span>
              </th>
              <th class="col-price" @click="setSort('new_aud')">
                New <span class="sort-indicator">{{ sortIndicator('new_aud') }}</span>
              </th>
              <th class="col-actions"></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in items" :key="item.id">
              <td class="col-title">
                <a
                  v-if="item.page_url"
                  :href="item.page_url"
                  target="_blank"
                  rel="noopener"
                  class="title-link"
                >{{ item.title }}</a>
                <span v-else>{{ item.title }}</span>
                <span v-if="isInCollection(item)" class="owned-badge" title="Already in your collection">✓ Owned</span>
              </td>
              <td class="col-platform">
                <span class="badge">{{ item.platform }}</span>
              </td>
              <td class="col-price">
                <span v-if="item.loose_aud != null" class="price">{{ money(item.loose_aud) }}</span>
                <span v-else class="na-value">N/A</span>
              </td>
              <td class="col-price">
                <span v-if="item.cib_aud != null" class="price">{{ money(item.cib_aud) }}</span>
                <span v-else class="na-value">N/A</span>
              </td>
              <td class="col-price">
                <span v-if="item.new_aud != null" class="price">{{ money(item.new_aud) }}</span>
                <span v-else class="na-value">N/A</span>
              </td>
              <td class="col-actions">
                <button
                  v-if="linkedGameId"
                  class="btn btn-sm btn-primary"
                  :disabled="applyLoadingId === item.id"
                  @click="applyToLinkedGame(item)"
                >
                  {{ applyLoadingId === item.id ? 'Applying…' : 'Use Price' }}
                </button>
                <button v-else class="btn btn-sm btn-primary" @click="openAddModal(item)">+ Add</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Pagination -->
      <div class="pagination mt-3">
        <button class="btn btn-secondary" :disabled="page <= 1" @click="loadPage(page - 1)">
          ← Prev
        </button>
        <span class="page-info">Page {{ page }} of {{ totalPages }}</span>
        <button class="btn btn-secondary" :disabled="page >= totalPages" @click="loadPage(page + 1)">
          Next →
        </button>
      </div>
    </template>

    <!-- Quick-Add Modal -->
    <div v-if="addModal.open" class="modal-backdrop" @click.self="closeAddModal">
      <div class="modal">
        <h2>Add to Collection</h2>
        <p class="modal-game-title">{{ addModal.item?.title }}</p>
        <p class="text-muted">{{ addModal.item?.platform }}</p>

        <div class="form-group">
          <label>Condition</label>
          <select v-model="addModal.condition" class="filter-select w-full">
            <option value="">– not set –</option>
            <option>Mint</option>
            <option>Very Good</option>
            <option>Good</option>
            <option>Fair</option>
            <option>Poor</option>
          </select>
        </div>

        <div class="form-group">
          <label>Completeness</label>
          <select v-model="addModal.completeness" class="filter-select w-full">
            <option value="">– not set –</option>
            <option>Complete</option>
            <option>Game Only</option>
            <option>Box Only</option>
            <option>Manual Only</option>
          </select>
        </div>

        <div class="form-group">
          <label>Purchase price ($)</label>
          <input v-model="addModal.purchasePrice" type="number" step="0.01" min="0" class="search-input w-full" placeholder="0.00" />
        </div>

        <div class="modal-actions">
          <button class="btn btn-secondary" @click="closeAddModal">Cancel</button>
          <button class="btn btn-primary" :disabled="addModal.saving" @click="confirmAdd">
            {{ addModal.saving ? 'Adding…' : 'Add to Collection' }}
          </button>
        </div>

        <p v-if="addModal.error" class="error-text">{{ addModal.error }}</p>
        <p v-if="addModal.success" class="success-text">✓ Added to your collection!</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { priceApi, priceCatalogApi, gamesApi, platformsApi } from '../api'
import { money } from '../utils/money'
import { notifyError, notifySuccess } from '../composables/useNotifications'
import StickyControls from '../components/StickyControls.vue'
import ToolbarMenu from '../components/ToolbarMenu.vue'

// Known platform slug mapping (mirrors backend PLATFORM_SLUGS)
const platformSlugs = [
  ['PlayStation 5', 'playstation-5'],
  ['PlayStation 4', 'playstation-4'],
  ['PlayStation 3', 'playstation-3'],
  ['PlayStation 2', 'playstation-2'],
  ['PlayStation', 'playstation'],
  ['PSP', 'psp'],
  ['PS Vita', 'ps-vita'],
  ['Xbox Series X/S', 'xbox-series-x'],
  ['Xbox One', 'xbox-one'],
  ['Xbox 360', 'xbox-360'],
  ['Xbox', 'xbox'],
  ['Nintendo Switch', 'nintendo-switch'],
  ['Nintendo Switch 2', 'nintendo-switch-2'],
  ['Wii U', 'wii-u'],
  ['Wii', 'wii'],
  ['GameCube', 'gamecube'],
  ['Nintendo 64', 'nintendo-64'],
  ['SNES', 'super-nintendo'],
  ['NES', 'nes'],
  ['Game Boy Advance', 'gameboy-advance'],
  ['Game Boy Color', 'gameboy-color'],
  ['Game Boy', 'gameboy'],
  ['Nintendo 3DS', '3ds'],
  ['Nintendo DS', 'nintendo-ds'],
  ['Sega Dreamcast', 'sega-dreamcast'],
  ['Sega Saturn', 'sega-saturn'],
  ['Sega Genesis/Mega Drive', 'sega-genesis'],
  ['Sega Master System', 'sega-master-system'],
  ['Sega Game Gear', 'game-gear'],
]

const items = ref([])
const platforms = ref([])
const total = ref(0)
const page = ref(1)
const limit = 50
const loading = ref(false)

const search = ref('')
const selectedPlatform = ref('')
const sortField = ref('title')
const sortOrder = ref('asc')

const scraping = ref(false)
const enrichingLibrary = ref(false)
const scrapeTarget = ref('all')
const scrapeResult = ref(null)
const linkedGameId = ref(null)
const applyLoadingId = ref(null)
const libraryMarkers = ref(new Set()) // Combined "Title|Platform" keys
const route = useRoute()
const router = useRouter()

let searchTimer = null

// The toolbar's pills (Lucide gamepad-2 for Platform).
const GAMEPAD = 'M6 11h4M8 9v4M15 12h.01M18 10h.01M17.32 5H6.68a4 4 0 0 0-3.978 3.59c-.006.052-.01.101-.017.152C2.604 9.416 2 14.456 2 16a3 3 0 0 0 3 3c1 0 1.5-.5 2-1l1.414-1.414A2 2 0 0 1 9.828 16h4.344a2 2 0 0 1 1.414.586L17 18c.5.5 1 1 2 1a3 3 0 0 0 3-3c0-1.545-.604-6.584-.685-7.258-.007-.05-.011-.1-.017-.151A4 4 0 0 0 17.32 5z'
const SORT_OPTIONS = [
  { value: 'title', label: 'Title', icon: 'M4 7V4h16v3M9 20h6M12 4v16' },
  { value: 'loose_aud', label: 'Loose price', icon: 'M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6' },
  { value: 'cib_aud', label: 'CIB price', icon: 'M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6' },
  { value: 'new_aud', label: 'New price', icon: 'M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6' },
]
const platformOptions = computed(() => [
  { value: '', label: 'All platforms' },
  ...platforms.value.map(p => ({ value: p, label: p })),
])
const scrapeOptions = [{ value: 'all', label: 'All platforms' }, ...platformSlugs.map(([label, slug]) => ({ value: slug, label }))]
const searchRef = ref(null)

function pickPlatform(p) {
  if (p === selectedPlatform.value) return
  selectedPlatform.value = p
  loadPage(1)
}

function pickSort(field) {
  if (field === sortField.value) return
  sortField.value = field
  sortOrder.value = 'asc'
  loadPage(1)
}

function clearSearch() {
  search.value = ''
  clearTimeout(searchTimer)
  loadPage(1)
  searchRef.value?.focus()
}

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / limit)))

function buildParams() {
  const p = new URLSearchParams()
  if (search.value) p.set('search', search.value)
  if (selectedPlatform.value) p.set('platform', selectedPlatform.value)
  p.set('sort', sortField.value)
  p.set('order', sortOrder.value)
  p.set('page', String(page.value))
  p.set('limit', String(limit))
  return p.toString() ? `?${p.toString()}` : ''
}

async function loadPage(p) {
  page.value = p
  loading.value = true
  try {
    const res = await priceCatalogApi.search(buildParams())
    if (res.ok && res.data) {
      items.value = res.data.items || []
      total.value = res.data.total || 0
    }
  } catch (e) {
    console.error('Failed to load price catalog:', e)
  } finally {
    loading.value = false
  }
}

async function loadPlatforms() {
  try {
    const res = await priceCatalogApi.platforms()
    if (res.ok && Array.isArray(res.data)) {
      platforms.value = res.data
    }
  } catch (e) {
    console.error('Failed to load catalog platforms:', e)
  }
}

async function loadLibraryMarkers() {
  try {
    const res = await gamesApi.list()
    if (res.ok && Array.isArray(res.data)) {
      const markers = new Set()
      res.data.forEach(g => {
        const key = `${String(g.title).toLowerCase()}|${String(g.platform_name).toLowerCase()}`
        markers.add(key)
      })
      libraryMarkers.value = markers
    }
  } catch (e) {
    console.error('Failed to load library markers:', e)
  }
}

function isInCollection(item) {
  const key = `${String(item.title).toLowerCase()}|${String(item.platform).toLowerCase()}`
  return libraryMarkers.value.has(key)
}

function onSearchInput() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => loadPage(1), 300)
}

function toggleOrder() {
  sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc'
  loadPage(1)
}

function setSort(field) {
  if (sortField.value === field) {
    toggleOrder()
  } else {
    sortField.value = field
    sortOrder.value = 'asc'
    loadPage(1)
  }
}

function sortIndicator(field) {
  if (sortField.value !== field) return ''
  return sortOrder.value === 'asc' ? '↑' : '↓'
}

async function startScrape(options = {}) {
  const forceAll = options.forceAll === true
  scraping.value = true
  scrapeResult.value = null
  try {
    const query = forceAll ? '' : search.value.trim()
    const scrapePlatform = forceAll
      ? 'all'
      : query
      ? (selectedPlatform.value || (scrapeTarget.value !== 'all' ? scrapeTarget.value : 'all'))
      : scrapeTarget.value
    const res = await priceCatalogApi.scrape(scrapePlatform, query)
    if (res.ok && res.data) {
      scrapeResult.value = res.data
      lastScraped.value = new Date().toLocaleString('en-AU')
      if (!query && scrapeTarget.value === 'all') {
        selectedPlatform.value = ''
      }
      await Promise.all([loadPage(1), loadPlatforms()])
    }
  } catch (e) {
    console.error('Scrape failed:', e)
  } finally {
    scraping.value = false
  }
}

function startMassScrape() {
  return startScrape({ forceAll: true })
}

async function startLibraryEnrich() {
  enrichingLibrary.value = true
  scrapeResult.value = null
  try {
    const res = await priceCatalogApi.enrichLibrary(160)
    if (res.ok && res.data) {
      scrapeResult.value = res.data
      lastScraped.value = new Date().toLocaleString('en-AU')
      await Promise.all([loadPage(1), loadPlatforms()])
    }
  } catch (e) {
    console.error('Library enrich failed:', e)
  } finally {
    enrichingLibrary.value = false
  }
}

async function clearCatalog() {
  if (!confirm('Delete all price catalog entries?')) return
  await priceCatalogApi.clear()
  items.value = []
  total.value = 0
  platforms.value = []
  scrapeResult.value = null
}

async function applyToLinkedGame(item) {
  const gameId = Number(linkedGameId.value)
  if (!Number.isFinite(gameId) || gameId <= 0) return
  applyLoadingId.value = item.id
  try {
    const applyRes = await priceApi.applyCatalog(gameId, item.id)
    if (!applyRes.ok) {
      const detail = applyRes.data?.detail
      notifyError(detail?.message || detail || 'Could not apply catalog price.')
      return
    }
    notifySuccess(`Price from "${item.title}" applied to game #${gameId}.`)
    const returnTo = typeof route.query.returnTo === 'string' ? route.query.returnTo.trim() : ''
    if (returnTo) {
      await router.push(returnTo)
    }
  } catch (e) {
    console.error('Apply catalog price failed:', e)
    notifyError('Could not apply catalog price.')
  } finally {
    applyLoadingId.value = null
  }
}

// ── Quick-Add Modal ───────────────────────────────────────────────────────────
const backendPlatforms = ref([])

const addModal = ref({
  open: false,
  item: null,
  condition: '',
  completeness: '',
  purchasePrice: '',
  saving: false,
  error: '',
  success: false,
})

function openAddModal(item) {
  addModal.value = {
    open: true,
    item,
    condition: '',
    completeness: '',
    purchasePrice: '',
    saving: false,
    error: '',
    success: false,
  }
}

function closeAddModal() {
  addModal.value.open = false
}

async function confirmAdd() {
  const item = addModal.value.item
  if (!item) return

  // Find matching platform_id from backend platforms list
  const platformMatch = backendPlatforms.value.find(
    p => p.name.toLowerCase() === item.platform.toLowerCase()
  )

  if (!platformMatch) {
    addModal.value.error = `Platform "${item.platform}" not found in your platform list.`
    return
  }

  addModal.value.saving = true
  addModal.value.error = ''
  addModal.value.success = false

  const payload = {
    title: item.title,
    platform_id: platformMatch.id,
    condition: addModal.value.condition || null,
    completeness: addModal.value.completeness || null,
    purchase_price: addModal.value.purchasePrice ? parseFloat(addModal.value.purchasePrice) : null,
    current_value: item.loose_aud ?? null,
  }

  try {
    const res = await gamesApi.create(payload)
    if (res.ok) {
      addModal.value.success = true
      setTimeout(closeAddModal, 1200)
    } else {
      addModal.value.error = res.data?.message || 'Failed to add game.'
    }
  } catch (e) {
    addModal.value.error = 'Network error.'
  } finally {
    addModal.value.saving = false
  }
}

onMounted(async () => {
  const routeSearch = typeof route.query.search === 'string' ? route.query.search : ''
  const routePlatform = typeof route.query.platform === 'string' ? route.query.platform.trim() : ''
  const routeLinkGame = typeof route.query.linkGame === 'string' ? route.query.linkGame : ''
  if (routeSearch) search.value = routeSearch
  if (routeLinkGame && Number.isFinite(Number(routeLinkGame))) {
    linkedGameId.value = Number(routeLinkGame)
  }

  await loadPlatforms()
  await loadLibraryMarkers()
  if (routePlatform) {
    const matched = platforms.value.find(p => String(p).toLowerCase() === routePlatform.toLowerCase())
    selectedPlatform.value = matched || routePlatform
  }
  await loadPage(1)
  try {
    const res = await platformsApi.list()
    if (res.ok && Array.isArray(res.data)) {
      backendPlatforms.value = res.data
    }
  } catch {}
})
</script>

<style scoped>
/* ── Toolbar (style.css .tb; on a phone StickyControls sets the bar's own spacing) ── */
@media (min-width: 769px) {
  .tb {
    margin-top: 1.25rem;
    margin-bottom: 1.25rem;
  }
}

.tb-end {
  flex-wrap: wrap;
  justify-content: flex-end;
}

/* The selects left in the scrape bar and the add form. */
.search-input,
.filter-select {
  width: auto;
  min-width: 150px;
}

/* ── Catalog bar ── */
/* The pills wrap onto more lines rather than squeezing the date out. */
.scrape-controls {
  flex-wrap: wrap;
  justify-content: flex-end;
}

.tb-pill-danger {
  color: var(--error);
  border-color: color-mix(in srgb, var(--error) 40%, transparent);
}

.tb-pill-danger:hover {
  border-color: var(--error);
}

.scrape-notice {
  background: var(--bg-light);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 0.75rem 1rem;
  font-size: 0.9rem;
  color: var(--text-muted);
}

.scrape-result {
  background: var(--bg-light);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 0.75rem 1rem;
  font-size: 0.9rem;
  color: var(--text);
}

.scrape-kpi {
  display: block;
  margin-top: 0.2rem;
  color: var(--text-muted);
  font-size: 0.82rem;
}

.filter-notice {
  font-size: 0.85rem;
  color: #fbbf24;
}

.link-notice {
  background: rgba(59, 130, 246, 0.1);
  border: 1px solid rgba(59, 130, 246, 0.28);
  border-radius: 8px;
  padding: 0.6rem 0.8rem;
  font-size: 0.85rem;
  color: #bfdbfe;
}

/* ── Table ── */
.table-wrap {
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: 10px;
}

.price-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
}

.price-table thead th {
  background: rgba(0,0,0,0.2);
  padding: 0.75rem 1rem;
  text-align: left;
  font-weight: 600;
  color: var(--text-muted);
  border-bottom: 1px solid var(--glass-border);
  white-space: nowrap;
  user-select: none;
}

.price-table thead th.col-price {
  cursor: pointer;
}

.price-table thead th.col-price:hover {
  color: var(--text);
}

.sort-indicator {
  color: var(--primary);
  margin-left: 0.25rem;
}

.price-table tbody tr {
  border-bottom: 1px solid var(--glass-border);
  transition: background 0.1s;
}

.price-table tbody tr:last-child {
  border-bottom: none;
}

.price-table tbody tr:hover {
  background: rgba(255,255,255,0.02);
}

.price-table td {
  padding: 0.65rem 1rem;
  vertical-align: middle;
}

.col-title {
  max-width: 260px;
}

.col-platform {
  white-space: nowrap;
}

.col-price {
  text-align: right;
  white-space: nowrap;
}

.col-actions {
  text-align: right;
  white-space: nowrap;
}

.title-link {
  color: var(--text);
  text-decoration: none;
}

.title-link:hover {
  color: var(--primary);
  text-decoration: underline;
}

.owned-badge {
  display: inline-block;
  margin-left: 0.5rem;
  font-size: 0.75rem;
  font-weight: 700;
  padding: 0.15rem 0.5rem;
  background: rgba(16, 185, 129, 0.15);
  color: #10b981;
  border-radius: 4px;
  border: 1px solid rgba(16, 185, 129, 0.3);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.price {
  font-variant-numeric: tabular-nums;
  color: var(--primary);
  font-weight: 500;
}

.na-value {
  color: var(--text-muted);
}

/* ── Pagination ── */
.pagination {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
}

.page-info {
  font-size: 0.9rem;
  color: var(--text-muted);
}

/* ── Modal ── */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 200;
  padding: 1rem;
}

.modal {
  background: var(--bg-light);
  border: 1px solid var(--glass-border);
  backdrop-filter: var(--card-blur);
  -webkit-backdrop-filter: var(--card-blur);
  border-radius: 12px;
  padding: 1.5rem;
  width: 100%;
  max-width: 400px;
  box-shadow: var(--glass-shadow);
}

.modal h2 {
  margin: 0 0 0.25rem;
}

.modal-game-title {
  font-weight: 600;
  font-size: 1rem;
  margin: 0 0 0.1rem;
}

.form-group {
  margin-top: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.form-group label {
  font-size: 0.85rem;
  color: var(--text-muted);
}

.w-full {
  width: 100%;
}

.modal-actions {
  display: flex;
  gap: 0.75rem;
  justify-content: flex-end;
  margin-top: 1.25rem;
}

.btn-danger-outline {
  background: transparent;
  border: 1px solid var(--danger, #e74c3c);
  color: var(--danger, #e74c3c);
}

.btn-danger-outline:hover:not(:disabled) {
  background: var(--danger, #e74c3c);
  color: #fff;
}

.error-text {
  color: var(--danger, #e74c3c);
  font-size: 0.85rem;
  margin-top: 0.5rem;
}

.success-text {
  color: #27ae60;
  font-size: 0.85rem;
  margin-top: 0.5rem;
}

/* ── Responsive ── */
@media (max-width: 639px) {
  .search-input,
  .filter-select {
    width: 100%;
  }

  .col-platform {
    display: none;
  }
}
</style>
