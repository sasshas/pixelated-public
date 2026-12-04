<template>
  <div class="container add-page">
    <header class="add-head">
      <h1>{{ collecting ? 'Add to collection' : isEditMode ? 'Edit item' : step === 'find' ? 'Add an item' : 'Your copy' }}</h1>
      <p v-if="step === 'find'" class="text-muted add-sub">
        {{ currentType.search ? 'Find it first: the details fill themselves in.' : 'Give it a name, then describe your copy.' }}
      </p>
    </header>

    <!-- ── Step 1: find it ─────────────────────────────────────────────── -->
    <section v-if="step === 'find'" class="find">
      <div class="tb-group type-row" role="radiogroup" aria-label="What are you adding?">
        <button
          v-for="t in TYPES"
          :key="t.value"
          type="button"
          role="radio"
          class="tb-seg"
          :class="{ active: game.item_type === t.value }"
          :aria-checked="game.item_type === t.value"
          @click="setType(t.value)"
        >{{ t.label }}</button>
      </div>

      <form class="tb-search find-search" role="search" @submit.prevent="submitFind">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></svg>
        <input
          ref="findInput"
          v-model="query"
          type="search"
          enterkeyhint="search"
          autocomplete="off"
          :placeholder="currentType.search ? `${currentType.label} title or barcode` : `${currentType.label} name or barcode`"
          :aria-label="currentType.search ? 'Title or barcode' : 'Name or barcode'"
        />
        <button v-if="query" type="button" class="tb-search-clear" aria-label="Clear" @click="clearQuery">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12" /></svg>
        </button>
        <button
          v-if="scannerFeatureEnabled"
          type="button"
          class="find-scan"
          aria-label="Scan a barcode"
          title="Scan a barcode"
          @click="openScanner"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7V5a2 2 0 0 1 2-2h2M17 3h2a2 2 0 0 1 2 2v2M21 17v2a2 2 0 0 1-2 2h-2M7 21H5a2 2 0 0 1-2-2v-2M7 8v8M11 8v8M15 8v8M18 8v8" /></svg>
        </button>
      </form>

      <div v-if="game.item_type === 'figure'" class="tb-row source-row">
        <span class="tb-count">Look up in</span>
        <div class="tb-group">
          <button type="button" class="tb-seg" :class="{ active: figureSource === 'hobbydb' }" @click="setFigureSource('hobbydb')">HobbyDB</button>
          <button type="button" class="tb-seg" :class="{ active: figureSource === 'mfc' }" @click="setFigureSource('mfc')">MyFigureCollection</button>
        </div>
      </div>

      <div v-if="existingMatch" class="notice notice-warn">
        <span>Already in your collection: <strong>{{ existingMatch.title }}</strong><template v-if="existingMatch.platform_name"> ({{ existingMatch.platform_name }})</template></span>
        <router-link :to="`/game/${existingMatch.id}`" class="tb-pill">View it</router-link>
      </div>
      <p v-if="barcodeInfo" class="find-status text-muted">{{ barcodeInfo }}</p>

      <div v-if="searching && !results.length" class="find-status text-muted">Searching…</div>
      <template v-else-if="searched">
        <p v-if="sourceNote" class="find-status text-muted">{{ sourceNote }}</p>
        <p v-if="!results.length" class="find-status text-muted">Nothing found for “{{ lastQuery }}”.</p>
      </template>

      <div v-if="results.length" class="results" :class="{ stale: searching }">
        <article v-for="r in rankedResults" :key="resultKey(r)" class="result">
          <button type="button" class="result-cover" :aria-label="`Choose ${r.title}`" @click="pick(r)">
            <img v-if="r.cover_url" :src="r.cover_url" alt="" loading="lazy" decoding="async" />
            <span v-else class="result-emoji" aria-hidden="true">{{ typeEmoji }}</span>
          </button>
          <button type="button" class="result-title" :title="r.title" @click="pick(r)">{{ r.title }}</button>
          <p class="result-line">{{ resultLine(r) }}</p>
          <div v-if="chipsFor(r).length" class="chips" :aria-label="`Choose ${r.title} on`">
            <button
              v-for="c in chipsFor(r)"
              :key="c.platformId"
              type="button"
              class="chip"
              :title="`${r.title} on ${c.name}`"
              @click="pick(r, c.platformId)"
            >{{ c.label }}</button>
          </div>
        </article>
      </div>

      <div class="find-foot">
        <span class="text-muted">{{ results.length ? "Not the right one?" : currentType.search ? "Can't find it?" : '' }}</span>
        <button type="button" class="btn btn-secondary" @click="goManual">
          {{ currentType.search ? 'Add it manually' : 'Continue' }}
        </button>
        <button v-if="isEditMode" type="button" class="btn btn-secondary" @click="step = 'details'">Back to the item</button>
      </div>
    </section>

    <!-- ── Step 2: your copy ───────────────────────────────────────────── -->
    <form v-else class="details" @submit.prevent="saveGame">
      <section class="card hero">
        <div class="hero-cover-col">
          <div class="hero-cover">
            <img v-if="game.cover_url" :src="game.cover_url" alt="" />
            <span v-else class="result-emoji" aria-hidden="true">{{ typeEmoji }}</span>
            <button v-if="game.cover_url" type="button" class="hero-cover-remove" aria-label="Remove cover" title="Remove cover" @click="game.cover_url = ''">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12" /></svg>
            </button>
          </div>
          <input ref="coverFileInput" type="file" accept="image/*" capture="environment" hidden @change="onCoverFileSelected" />
          <button type="button" class="tb-pill hero-upload" :disabled="coverUploading" @click="coverFileInput.click()">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h3l2-3h6l2 3h3a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V8a1 1 0 0 1 1-1z" /><circle cx="12" cy="13" r="3.5" /></svg>
            {{ coverUploading ? 'Uploading…' : 'Photo' }}
          </button>
          <span v-if="coverUploadError" class="field-error">{{ coverUploadError }}</span>
        </div>

        <div class="hero-info">
          <p class="hero-kicker">{{ currentType.label }}<template v-if="pickedSource"> · from {{ SOURCE_NAMES[pickedSource] || pickedSource }}</template></p>
          <h2 class="hero-title">{{ game.title || 'Untitled' }}</h2>
          <p v-if="heroLine" class="hero-line">{{ heroLine }}</p>
          <p v-if="game.genre" class="hero-genre">{{ game.genre }}</p>
          <p v-if="game.description && !detailsOpen" class="hero-desc">{{ game.description }}</p>
          <div class="hero-actions">
            <button type="button" class="tb-pill" :aria-expanded="detailsOpen" @click="detailsOpen = !detailsOpen">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z" /></svg>
              {{ detailsOpen ? 'Done editing' : 'Edit details' }}
            </button>
            <button type="button" class="tb-pill" @click="backToFind">
              <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></svg>
              {{ isEditMode ? 'Look up again' : 'Change' }}
            </button>
          </div>
        </div>
      </section>

      <!-- A cover per region from GameTDB (the box art you actually own), next to the database's own cover. -->
      <section v-if="boxScans.length" class="covers" aria-label="Box art">
        <div class="section-head">
          <h3>Box art</h3>
          <span class="text-muted">Box scans from GameTDB</span>
        </div>
        <div class="cover-strip">
          <button
            v-for="c in coverChoices"
            :key="c.url"
            type="button"
            class="cover-choice"
            :class="{ active: game.cover_url === c.url }"
            :aria-pressed="game.cover_url === c.url"
            @click="game.cover_url = c.url"
          >
            <img :src="c.url" alt="" loading="lazy" decoding="async" />
            <span>{{ c.label }}</span>
          </button>
        </div>
      </section>

      <section v-if="detailsOpen" class="card section">
        <div class="section-head"><h3>Details</h3></div>
        <div class="field-grid">
          <div class="form-group span-2">
            <label for="f-title">Title *</label>
            <input id="f-title" ref="titleInput" v-model="game.title" required />
          </div>
          <div class="form-group">
            <label for="f-type">Type</label>
            <select id="f-type" v-model="game.item_type">
              <option v-for="t in TYPES" :key="t.value" :value="t.value">{{ t.label }}</option>
            </select>
          </div>
          <div class="form-group">
            <label for="f-release">Release date</label>
            <input id="f-release" v-model="game.release_date" type="date" />
          </div>
          <div class="form-group">
            <label for="f-dev">Developer</label>
            <input id="f-dev" v-model="game.developer" :placeholder="rawgDetailsLoading ? 'Fetching…' : ''" />
          </div>
          <div class="form-group">
            <label for="f-pub">Publisher</label>
            <input id="f-pub" v-model="game.publisher" :placeholder="rawgDetailsLoading ? 'Fetching…' : ''" />
          </div>
          <div class="form-group span-2">
            <label for="f-genre">Genre</label>
            <input id="f-genre" v-model="game.genre" placeholder="e.g. RPG, Platformer" />
          </div>
          <div class="form-group span-2">
            <label for="f-desc">Description</label>
            <textarea id="f-desc" v-model="game.description" rows="4"></textarea>
          </div>
        </div>
      </section>

      <div class="tb-group owned-toggle" role="radiogroup" aria-label="Do you own it?">
        <button type="button" role="radio" class="tb-seg" :class="{ active: !game.is_wishlist }" :aria-checked="!game.is_wishlist" @click="game.is_wishlist = false">In my collection</button>
        <button type="button" role="radio" class="tb-seg" :class="{ active: game.is_wishlist }" :aria-checked="game.is_wishlist" @click="game.is_wishlist = true">On my wishlist</button>
      </div>

      <section class="card section">
        <div class="section-head"><h3>{{ game.is_wishlist ? 'What you want' : 'Your copy' }}</h3></div>

        <div v-if="pickedChips.length > 1" class="platform-pick">
          <span class="text-muted">{{ game.platform_id ? 'Platform' : 'Which one is it?' }}</span>
          <div class="chips">
            <button
              v-for="c in pickedChips"
              :key="c.platformId"
              type="button"
              class="chip"
              :class="{ active: Number(game.platform_id) === c.platformId }"
              :aria-pressed="Number(game.platform_id) === c.platformId"
              @click="game.platform_id = c.platformId"
            >{{ c.label }}</button>
          </div>
        </div>

        <div class="field-grid">
          <div class="form-group">
            <label for="f-platform">Platform {{ game.item_type === 'game' ? '*' : '' }}</label>
            <select id="f-platform" v-model="game.platform_id" :required="game.item_type === 'game'">
              <option value="">Select platform</option>
              <option v-for="p in platformOptions" :key="p.id" :value="p.id">{{ p.name }}</option>
            </select>
          </div>
          <div class="form-group">
            <label for="f-region">Region</label>
            <select id="f-region" v-model="game.region">
              <option value="">Select</option>
              <option v-for="r in REGIONS" :key="r">{{ r }}</option>
            </select>
          </div>
          <div class="form-group">
            <label for="f-complete">Completeness</label>
            <select id="f-complete" v-model="game.completeness">
              <option value="">Select</option>
              <option v-for="c in COMPLETENESS" :key="c">{{ c }}</option>
            </select>
          </div>
          <template v-if="!game.is_wishlist">
            <div class="form-group">
              <label for="f-condition">Condition</label>
              <select id="f-condition" v-model="game.condition">
                <option value="">Select</option>
                <option v-for="c in CONDITIONS" :key="c">{{ c }}</option>
              </select>
            </div>
            <div class="form-group">
              <label for="f-qty">Quantity</label>
              <input id="f-qty" v-model.number="game.quantity" type="number" min="1" step="1" required />
            </div>
            <div class="form-group">
              <label for="f-barcode">Barcode</label>
              <input id="f-barcode" v-model="game.barcode" inputmode="numeric" />
            </div>
          </template>

          <!-- Figures, Funko Pops and vinyl have a few fields of their own. -->
          <template v-if="game.item_type === 'figure' || game.item_type === 'funko'">
            <div class="form-group">
              <label for="f-char">Character</label>
              <input id="f-char" v-model="game.character_name" :placeholder="game.item_type === 'funko' ? 'e.g. Goku, Batman' : 'e.g. Rem, Saber'" />
            </div>
            <div class="form-group">
              <label for="f-series">Series</label>
              <input id="f-series" v-model="game.series_name" :placeholder="game.item_type === 'funko' ? 'e.g. Dragon Ball Z, DC' : 'e.g. Re:Zero, Fate'" />
            </div>
            <div v-if="game.item_type === 'figure'" class="form-group">
              <label for="f-scale">Scale</label>
              <input id="f-scale" v-model="game.scale" placeholder="e.g. 1/7, Nendoroid, figma" />
            </div>
            <div v-else class="form-group">
              <label for="f-funko">Funko #</label>
              <input id="f-funko" v-model="game.funko_number" placeholder="e.g. 123" />
            </div>
          </template>
          <div v-if="game.item_type === 'vinyl'" class="form-group">
            <label for="f-vinyl">Format</label>
            <select id="f-vinyl" v-model="game.vinyl_format">
              <option value="">Select</option>
              <option v-for="f in VINYL_FORMATS" :key="f">{{ f }}</option>
            </select>
          </div>
        </div>
      </section>

      <section class="card section">
        <template v-if="game.is_wishlist">
          <div class="section-head"><h3>Price</h3></div>
          <div class="field-grid">
            <div class="form-group">
              <label for="f-max">Most you'd pay ($)</label>
              <input id="f-max" v-model.number="game.wishlist_max_price" type="number" step="0.01" min="0" inputmode="decimal" />
            </div>
            <div class="form-group">
              <label for="f-value-w">Going for ($)</label>
              <input id="f-value-w" v-model.number="game.current_value" type="number" step="0.01" min="0" inputmode="decimal" />
            </div>
          </div>
        </template>
        <template v-else>
          <div class="section-head"><h3>Purchase</h3></div>
          <div class="field-grid">
            <div class="form-group">
              <label for="f-paid">Price paid ($)</label>
              <input id="f-paid" v-model.number="game.purchase_price" type="number" step="0.01" min="0" inputmode="decimal" />
            </div>
            <div class="form-group">
              <label for="f-value">Worth now ($)</label>
              <input id="f-value" v-model.number="game.current_value" type="number" step="0.01" min="0" inputmode="decimal" />
            </div>
            <div class="form-group">
              <label for="f-bought">Bought on</label>
              <input id="f-bought" v-model="game.purchase_date" type="date" />
            </div>
            <div class="form-group">
              <label for="f-location">Kept in</label>
              <input id="f-location" v-model="game.location" placeholder="e.g. Shelf A, Box 3" />
            </div>
          </div>
        </template>
      </section>

      <!-- How it plays: filled in from IGDB, corrected here. Only sent when something is changed, so a game whose play
           modes haven't been looked up yet still is. -->
      <section v-if="isEditMode && game.item_type === 'game'" id="play-modes" class="card section">
        <div class="section-head">
          <h3>How it plays</h3>
          <span class="text-muted">{{ playForm.edited || playTouched ? 'Set by you' : playLoaded ? 'From IGDB' : 'Not looked up yet' }}</span>
        </div>

        <p class="play-label">Players</p>
        <div class="play-counts">
          <button
            type="button"
            class="chip play-chip"
            :class="{ active: playForm.single }"
            :aria-pressed="playForm.single"
            @click="togglePlayFlag('single')"
          >Single player</button>
          <div v-for="c in MODE_COUNTS" :key="c.value" class="play-count">
            <button
              type="button"
              class="chip play-chip"
              :class="{ active: playForm.counts[c.value].on }"
              :aria-pressed="playForm.counts[c.value].on"
              :title="c.hint"
              @click="togglePlayCount(c.value)"
            >{{ c.label }}</button>
            <label v-if="playForm.counts[c.value].on" class="play-players">
              up to
              <input
                v-model.number="playForm.counts[c.value].players"
                type="number"
                min="2"
                max="999"
                step="1"
                inputmode="numeric"
                placeholder="?"
                :aria-label="`${c.label}: most players`"
                @input="playTouched = true"
              />
              players
            </label>
          </div>
        </div>

        <p class="play-label">Features</p>
        <div class="chips">
          <button
            v-for="f in PLAY_FEATURES"
            :key="f.value"
            type="button"
            class="chip play-chip"
            :class="{ active: playForm[f.value] }"
            :aria-pressed="playForm[f.value]"
            @click="togglePlayFlag(f.value)"
          >{{ f.label }}</button>
        </div>

        <p class="play-label">Perspective</p>
        <div class="chips">
          <button
            v-for="v in PERSPECTIVES"
            :key="v.value"
            type="button"
            class="chip play-chip"
            :class="{ active: playForm.perspectives.includes(v.value) }"
            :aria-pressed="playForm.perspectives.includes(v.value)"
            @click="togglePerspective(v.value)"
          >{{ v.label }}</button>
        </div>
      </section>

      <section class="card section">
        <div class="section-head"><h3>Notes</h3></div>
        <textarea v-model="game.notes" rows="3" aria-label="Notes" placeholder="Anything worth remembering about this one"></textarea>
      </section>

      <div v-if="duplicateWarning" ref="duplicateNotice" class="notice notice-warn" role="alert">
        <span>{{ duplicateWarning.wishlist ? 'This is already on your wishlist for that platform.' : 'This is already in your collection on that platform.' }}</span>
        <div class="notice-actions">
          <router-link v-if="duplicateWarning.existing_id" :to="`/game/${duplicateWarning.existing_id}`" class="tb-pill">View it</router-link>
          <button type="button" class="tb-pill" :disabled="saving" @click="saveAnyway">Save anyway</button>
        </div>
      </div>

      <div class="action-bar">
        <button type="button" class="btn btn-secondary" @click="cancel">Cancel</button>
        <button type="submit" class="btn btn-primary" :disabled="saving">
          {{ saving ? 'Saving…' : collecting ? 'Add to collection' : isEditMode ? 'Save changes' : game.is_wishlist ? 'Add to wishlist' : 'Add to collection' }}
        </button>
      </div>
    </form>

    <!-- Barcode scanner (off for now: scannerFeatureEnabled) -->
    <div v-if="scannerFeatureEnabled && scannerOpen" class="scanner-overlay" @click.self="closeScanner">
      <div class="scanner-modal">
        <div class="scanner-header">
          <span>Scan Barcode</span>
          <button type="button" class="scanner-close" @click="closeScanner">✕</button>
        </div>
        <div class="scanner-body">
          <video ref="scannerVideo" class="scanner-video" autoplay playsinline muted></video>
          <div class="scanner-reticle"></div>
          <p v-if="scannerError" class="scanner-error">{{ scannerError }}</p>
          <p v-else class="scanner-hint">Point camera at barcode {{ scannerMode ? `(${scannerMode})` : '' }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { gamesApi, lookupApi, platformsApi } from '../api'
import { useGameStore } from '../stores/useGameStore'
import { MODE_COUNTS, MODE_FLAGS, PERSPECTIVES, parsePlayModes, players } from '../utils/playModes'
import { notifyError, notifySuccess } from '../composables/useNotifications'
import { chipsFor as matchChips, normalizeText } from '../utils/platformMatch'

// What can be added, and where each kind is looked up (none: typed in by hand).
const TYPES = [
  { value: 'game', label: 'Game', search: 'combined', emoji: '🎮' },
  { value: 'console', label: 'Console', emoji: '🕹️' },
  { value: 'controller', label: 'Controller', emoji: '🎮' },
  { value: 'accessory', label: 'Accessory', emoji: '🔌' },
  { value: 'figure', label: 'Figure', search: 'hobbydb', emoji: '🗿' },
  { value: 'funko', label: 'Funko Pop', search: 'hobbydb', emoji: '🧸' },
  { value: 'comic', label: 'Comic', search: 'comicvine', emoji: '🦸' },
  { value: 'manga', label: 'Manga', search: 'comicvine', emoji: '📚' },
  { value: 'vinyl', label: 'Vinyl', emoji: '💿' },
  { value: 'misc', label: 'Misc', emoji: '📦' },
]
const SOURCE_NAMES = { igdb: 'IGDB', rawg: 'RAWG', comicvine: 'ComicVine', hobbydb: 'HobbyDB', mfc: 'MyFigureCollection' }
const REGIONS = ['PAL', 'NTSC', 'EU', 'US', 'JP']
const CONDITIONS = ['Mint', 'Good', 'Fair', 'Poor']
const COMPLETENESS = ['New/Sealed', 'CIB (Complete In Box)', 'Box + Game', 'Game + Manual', 'Loose']
const VINYL_FORMATS = ['LP', 'EP', 'Single', 'Double LP', 'Box Set']
// The cover-related fields a database fills in; cleared when another result is picked so nothing stale is left over.
const METADATA_FIELDS = ['igdb_id', 'comicvine_id', 'hobbydb_id', 'mfc_id', 'genre', 'description', 'developer', 'publisher', 'release_date']

const router = useRouter()
const route = useRoute()
const platforms = ref([])
const saving = ref(false)
const isEditMode = ref(false)
const editId = ref(null)
const wasWishlist = ref(false)      // editing: the item was on the wishlist when the form opened
/** Editing a wishlist item that's now set to "In my collection": you bought it. */
const collecting = computed(() => isEditMode.value && wasWishlist.value && !game.value.is_wishlist)

const step = ref('find')            // 'find' (search a database) or 'details' (describe your copy)
const detailsOpen = ref(false)      // the title / developer / description fields, shown when editing them
const query = ref('')
const lastQuery = ref('')
const results = ref([])
const searching = ref(false)
const searched = ref(false)
const searchSource = ref(null)
const searchErrors = ref({})
const figureSource = ref('hobbydb')
const pickedResult = ref(null)
const pickedSource = ref(null)
const sourceCover = ref(null)       // the picked result's own cover, so a box scan can be swapped back for it
const boxScans = ref([])
const existingMatch = ref(null)
const barcodeInfo = ref('')
const duplicateWarning = ref(null)  // { existing_id, wishlist } when the save was refused as a duplicate
const duplicateNotice = ref(null)
const saveForced = ref(false)
const findInput = ref(null)
const titleInput = ref(null)
const coverFileInput = ref(null)
const coverUploading = ref(false)
const coverUploadError = ref('')
const rawgDetailsLoading = ref(false)
let searchSeq = 0

const scannerOpen = ref(false)
const scannerError = ref('')
const scannerMode = ref('')
const scannerVideo = ref(null)
const scannerFeatureEnabled = false
let cameraStream = null
let scanFrame = null
let zxingControls = null

const game = ref(blankGame())

// ── How it plays (edit page only; utils/playModes.js) ──
const PLAY_FEATURES = MODE_FLAGS.filter(f => f.value !== 'single')
const playSaved = ref(null) // the play modes as loaded (null: never looked up)
const playLoaded = computed(() => playSaved.value != null)
const playTouched = ref(false)
const playForm = ref(playFormFrom(null))

function playFormFrom(modes) {
  const m = modes || {}
  const form = { perspectives: [...(m.perspectives || [])], counts: {}, edited: !!m.edited }
  for (const f of MODE_FLAGS) form[f.value] = !!m[f.value]
  for (const c of MODE_COUNTS) {
    const value = m[c.value]
    form.counts[c.value] = { on: value === true || players(value) > 0, players: players(value) || null }
  }
  return form
}

function togglePlayFlag(key) {
  playForm.value[key] = !playForm.value[key]
  playTouched.value = true
}

function togglePlayCount(key) {
  const count = playForm.value.counts[key]
  count.on = !count.on
  playTouched.value = true
}

function togglePerspective(value) {
  const list = playForm.value.perspectives
  playForm.value.perspectives = list.includes(value) ? list.filter(v => v !== value) : [...list, value]
  playTouched.value = true
}

function scrollToPlayModes() {
  document.getElementById('play-modes')?.scrollIntoView({ block: 'start' })
}

/** The play modes to save, from the form. */
function playModesPayload() {
  const form = playForm.value
  const saved = playSaved.value || {}
  const out = {}
  for (const f of MODE_FLAGS) if (form[f.value]) out[f.value] = true
  for (const c of MODE_COUNTS) {
    const count = form.counts[c.value]
    if (count.on) out[c.value] = players(count.players) || true
  }
  if (form.perspectives.length) out.perspectives = [...form.perspectives]
  // Co-op and multiplayer follow the counts; IGDB's bare "co-op" / "multiplayer" (no where or how many) is kept
  // while no count of that kind is set.
  const coopCounts = ['local_coop', 'online_coop']
  const multiCounts = [...coopCounts, 'local_versus', 'online_versus']
  if (coopCounts.some(k => out[k]) || (saved.coop && !coopCounts.some(k => saved[k]))) out.coop = true
  if (multiCounts.some(k => out[k]) || (saved.multiplayer && !multiCounts.some(k => saved[k]))) out.multiplayer = true
  for (const key of ['platform', 'igdb_id']) if (saved[key] != null) out[key] = saved[key]
  return out
}

function blankGame() {
  return {
    title: '', platform_id: '', item_type: 'game', quantity: 1, barcode: '', region: '', condition: '',
    completeness: '', purchase_price: null, current_value: null, purchase_date: null, notes: '', is_wishlist: false,
    igdb_id: null, comicvine_id: null, hobbydb_id: null, mfc_id: null, cover_url: null, genre: null, description: null,
    developer: null, publisher: null, release_date: null, location: null, wishlist_max_price: null,
    character_name: null, series_name: null, scale: null, funko_number: null, vinyl_format: null,
  }
}

const currentType = computed(() => TYPES.find(t => t.value === game.value.item_type) || TYPES[0])
const typeEmoji = computed(() => currentType.value.emoji)
const searchProvider = computed(() =>
  game.value.item_type === 'figure' ? figureSource.value : currentType.value.search || null
)

const selectedPlatformName = computed(() => {
  const id = Number(game.value.platform_id)
  return platforms.value.find(p => Number(p.id) === id)?.name || ''
})

/** "2008 · Nintendo EAD · Nintendo" */
const heroLine = computed(() => {
  const year = game.value.release_date ? String(game.value.release_date).slice(0, 4) : ''
  const companies = [game.value.developer, game.value.publisher].filter(Boolean)
  const unique = companies.filter((c, i) => companies.indexOf(c) === i)
  return [year, ...unique].filter(Boolean).join(' · ')
})

/** IGDB orders by relevance but doesn't always put the exact title first: those go to the top, the rest keep order. */
const rankedResults = computed(() => {
  const q = normalizeText(lastQuery.value)
  return results.value
    .map((r, i) => ({ r, i, exact: normalizeText(r.title) === q ? 0 : 1 }))
    .sort((a, b) => a.exact - b.exact || a.i - b.i)
    .map(x => x.r)
})

const sourceNote = computed(() => {
  const errors = searchErrors.value || {}
  if (searchSource.value === 'rawg') {
    return errors.igdb === 'igdb_not_configured'
      ? 'Showing RAWG results. Add your IGDB keys in Settings for better matches and covers.'
      : 'IGDB had nothing for this, so these are from RAWG.'
  }
  if (!results.value.length) {
    const failed = Object.entries(errors).filter(([, v]) => v).map(([k]) => SOURCE_NAMES[k] || k)
    if (failed.length) return `Couldn't search ${failed.join(' or ')}. Check the keys in Settings.`
  }
  return ''
})

/** The platform chips of the picked result: shown on step 2 when the game is on more than one of your platforms. */
const pickedChips = computed(() => (pickedResult.value ? chipsFor(pickedResult.value) : []))

/** The game's IGDB entry when editing an item (its platforms narrow the platform list, as when adding). */
const editResult = ref(null)

/** The platform list: only those the game is on (from IGDB or RAWG), plus the one already chosen. All of them when
 *  it's not a game, was added by hand, or none of the game's platforms are yours. */
const platformOptions = computed(() => {
  const result = pickedResult.value || editResult.value
  if (game.value.item_type !== 'game' || !result) return platforms.value
  const ids = new Set(chipsFor(result).map(c => c.platformId))
  if (!ids.size) return platforms.value
  const chosen = Number(game.value.platform_id)
  return platforms.value.filter(p => ids.has(Number(p.id)) || Number(p.id) === chosen)
})

const coverChoices = computed(() => {
  if (!boxScans.value.length) return []
  const own = sourceCover.value ? [{ url: sourceCover.value, label: SOURCE_NAMES[pickedSource.value] || 'Current' }] : []
  const scans = boxScans.value.map(s => ({ url: s.url, label: s.region, folder: s.folder }))
  // The region you picked first.
  const want = { PAL: ['AU', 'EN'], EU: ['EN', 'AU'], US: ['US'], NTSC: ['US'], JP: ['JA'] }[game.value.region] || []
  const rank = s => (want.includes(s.folder) ? want.indexOf(s.folder) : want.length + 1)
  return [...own, ...[...scans].sort((a, b) => rank(a) - rank(b))]
})

// ── Matching a database's platform names to yours ──────────────────────

const chipsFor = (result) => matchChips(result, platforms.value)

function resultKey(r) {
  return `${r.source}-${r.igdb_id || r.rawg_id || r.comicvine_id || r.hobbydb_id || r.mfc_id || r.title}`
}

/** "2008 · Wii, DS" (platforms you don't have included, so you can tell versions apart). */
function resultLine(r) {
  const year = r.release_date ? String(r.release_date).slice(0, 4) : ''
  const mine = chipsFor(r).length
  const names = mine ? [] : (r.platform_list?.map(p => p.abbr) || r.platforms || []).slice(0, 3)
  return [year, names.join(', ') || r.publisher].filter(Boolean).join(' · ')
}

// ── Step 1 ─────────────────────────────────────────────────────────────

function setType(value) {
  if (game.value.item_type === value) return
  game.value.item_type = value
  results.value = []
  searched.value = false
  if (query.value && searchProvider.value && !isBarcode(query.value)) runSearch()
}

function setFigureSource(value) {
  figureSource.value = value
  if (query.value) runSearch()
}

function clearQuery() {
  query.value = ''
  results.value = []
  searched.value = false
  barcodeInfo.value = ''
  existingMatch.value = null
  findInput.value?.focus()
}

function isBarcode(value) {
  const text = String(value || '').trim()
  return /^[\d\s-]+$/.test(text) && text.replace(/\D/g, '').length >= 8
}

function submitFind() {
  const text = query.value.trim()
  if (!text) return
  if (isBarcode(text)) return lookupBarcode(text)
  if (!searchProvider.value) return goManual()
  runSearch()
}

async function runSearch() {
  const text = query.value.trim()
  const provider = searchProvider.value
  if (!text || !provider) return
  const seq = ++searchSeq
  searching.value = true
  existingMatch.value = null
  barcodeInfo.value = ''
  try {
    const res = await (lookupApi[provider] || lookupApi.combined)(text)
    if (seq !== searchSeq) return
    const data = res.data || {}
    results.value = Array.isArray(data.results) ? data.results.slice(0, 20) : []
    searchSource.value = data.source || results.value[0]?.source || provider
    searchErrors.value = data.errors || (data.error ? { [provider]: data.error } : {})
    lastQuery.value = text
    searched.value = true
  } catch (e) {
    console.error('Search failed:', e)
    notifyError('Search failed.')
  } finally {
    if (seq === searchSeq) searching.value = false
  }
}

async function lookupBarcode(value) {
  const code = String(value || '').replace(/\D+/g, '')
  const seq = ++searchSeq
  searching.value = true
  barcodeInfo.value = 'Looking up the barcode…'
  existingMatch.value = null
  try {
    const res = await lookupApi.barcode(code)
    if (seq !== searchSeq) return
    if (!res.ok) {
      const detail = res.data?.detail
      barcodeInfo.value = detail?.message || detail || 'Barcode lookup failed.'
      return
    }
    const data = res.data || {}
    game.value.barcode = code
    existingMatch.value = data.existing?.id ? data.existing : null
    const found = data.title_candidates?.[0] || ''
    results.value = data.suggestions || []
    searchSource.value = results.value[0]?.source || null
    searchErrors.value = {}
    lastQuery.value = data.lookup_title || found
    searched.value = !!found
    if (results.value.length) {
      barcodeInfo.value = `Barcode ${code} is “${found}”. Pick the match below.`
    } else if (found) {
      barcodeInfo.value = `Barcode ${code} is “${found}”, but no database has it. Add it manually below.`
      game.value.title = game.value.title || found
    } else {
      barcodeInfo.value = `Nothing is known about barcode ${code}. You can still add it manually; the barcode is kept.`
    }
  } catch (e) {
    console.error('Barcode lookup failed:', e)
    barcodeInfo.value = 'Barcode lookup failed.'
  } finally {
    if (seq === searchSeq) searching.value = false
  }
}

/** Fill the item from a search result and move on to describing your copy. platformId: the chip that was tapped. */
function pick(result, platformId = null) {
  const g = game.value
  for (const field of METADATA_FIELDS) g[field] = null
  g.title = result.title || g.title
  sourceCover.value = result.cover_url || null
  if (result.cover_url) g.cover_url = result.cover_url

  if (result.source === 'igdb') {
    Object.assign(g, {
      igdb_id: result.igdb_id || null, genre: result.genre || null, description: result.description || null,
      release_date: result.release_date || null, developer: result.developer || null, publisher: result.publisher || null,
    })
  } else if (result.source === 'rawg') {
    Object.assign(g, { genre: result.genre || null, release_date: result.release_date || null })
    if (result.rawg_id) fillRawgDetails(result.rawg_id)
  } else if (result.source === 'comicvine') {
    Object.assign(g, {
      comicvine_id: result.comicvine_id, publisher: result.publisher || null,
      description: result.description || null, release_date: result.release_date || null,
    })
    if (g.item_type !== 'manga') g.item_type = 'comic'
  } else if (result.source === 'hobbydb' || result.source === 'mfc') {
    Object.assign(g, {
      [`${result.source}_id`]: result[`${result.source}_id`], publisher: result.publisher || null,
      description: result.description || null,
    })
    const title = String(result.title || '')
    if (result.source === 'hobbydb' && /funko|pop!|pop vinyl/i.test(title)) {
      g.item_type = 'funko'
      const number = title.match(/#(\d+)|No\.?\s*(\d+)/i)
      if (number) g.funko_number = number[1] || number[2]
    } else {
      g.item_type = 'figure'
    }
    for (const key of ['character_name', 'series_name', 'scale']) if (result[key]) g[key] = result[key]
  }

  // The platform: the chip tapped, else the one already chosen, else the only one of yours the game is on.
  const chips = chipsFor(result)
  if (platformId) g.platform_id = platformId
  else if (!g.platform_id && chips.length === 1) g.platform_id = chips[0].platformId

  pickedResult.value = result
  pickedSource.value = result.source
  detailsOpen.value = false
  step.value = 'details'
  scrollToTop()
}

/** RAWG's search results have no developer, publisher or description: fetch them for the picked game. */
async function fillRawgDetails(rawgId) {
  rawgDetailsLoading.value = true
  const picked = pickedResult.value
  try {
    const res = await lookupApi.rawgDetails(rawgId)
    if (!res.ok || res.data?.error || pickedResult.value !== picked) return
    game.value.developer = res.data.developer || game.value.developer
    game.value.publisher = res.data.publisher || game.value.publisher
    game.value.description = res.data.description || game.value.description
  } catch (e) {
    console.warn('RAWG details lookup failed:', e)
  } finally {
    rawgDetailsLoading.value = false
  }
}

/** Skip the database: what was typed becomes the title (unless it was a barcode). */
async function goManual() {
  const text = query.value.trim()
  if (text && !isBarcode(text) && !game.value.title) game.value.title = text
  if (!game.value.title && lastQuery.value && !isBarcode(lastQuery.value)) game.value.title = lastQuery.value
  pickedResult.value = null
  pickedSource.value = null
  sourceCover.value = null
  detailsOpen.value = true
  step.value = 'details'
  scrollToTop()
  await nextTick()
  if (!game.value.title) titleInput.value?.focus()
}

function backToFind() {
  if (!query.value && game.value.title) query.value = game.value.title
  step.value = 'find'
  scrollToTop()
  if (!results.value.length && query.value && searchProvider.value) runSearch()
  nextTick(() => findInput.value?.focus())
}

function scrollToTop() {
  // On phones the page scrolls inside the app layout, not the window.
  const box = document.getElementById('app')
  if (box && box.scrollHeight > box.clientHeight) box.scrollTo({ top: 0 })
  else window.scrollTo({ top: 0 })
}

// ── Box scans ──────────────────────────────────────────────────────────

let scanTimer = null
let scanSeq = 0
watch(
  () => [step.value, game.value.item_type, game.value.title, selectedPlatformName.value],
  ([s, type, title, platform]) => {
    clearTimeout(scanTimer)
    if (s !== 'details' || type !== 'game' || !title || !platform) {
      boxScans.value = []
      return
    }
    scanTimer = setTimeout(() => loadBoxScans(title, platform), 500)
  }
)

async function loadBoxScans(title, platform) {
  const seq = ++scanSeq
  try {
    const res = await lookupApi.boxScans(title, platform)
    if (seq !== scanSeq) return
    boxScans.value = res.ok ? res.data?.scans || [] : []
  } catch {
    if (seq === scanSeq) boxScans.value = []
  }
}

// ── Cover upload, saving ───────────────────────────────────────────────

async function onCoverFileSelected(event) {
  const file = event.target.files?.[0]
  if (!file) return
  coverUploadError.value = ''
  if (file.size > 5 * 1024 * 1024) {
    coverUploadError.value = 'File exceeds 5 MB limit.'
    event.target.value = ''
    return
  }
  coverUploading.value = true
  try {
    const form = new FormData()
    form.append('file', file)
    const res = await gamesApi.uploadCover(form)
    if (!res.ok) {
      const err = res.data || {}
      coverUploadError.value = err?.detail?.message || err?.detail || err?.error || 'Upload failed.'
      notifyError(coverUploadError.value)
      return
    }
    game.value.cover_url = res.data.url
    notifySuccess('Cover uploaded.')
  } catch (e) {
    coverUploadError.value = 'Upload failed.'
    console.error(e)
    notifyError('Upload failed.')
  } finally {
    coverUploading.value = false
    event.target.value = ''
  }
}

async function saveGame() {
  if (!game.value.title?.trim()) {
    detailsOpen.value = true
    await nextTick()
    titleInput.value?.focus()
    return
  }
  saving.value = true
  duplicateWarning.value = null
  try {
    const payload = { ...game.value, platform_id: Number(game.value.platform_id) || null }
    if (isEditMode.value && playTouched.value) payload.play_modes = playModesPayload()
    const res = isEditMode.value
      ? await gamesApi.update(editId.value, payload)
      : await gamesApi.create(payload, saveForced.value)
    if (res.status === 409) {
      const data = res.data?.detail || res.data || {}
      duplicateWarning.value = { existing_id: data.existing_id, wishlist: !!data.existing_wishlist }
      // It sits at the end of the form, usually off screen when Add is tapped.
      await nextTick()
      duplicateNotice.value?.scrollIntoView({ block: 'center' })
      return
    }
    if (res.ok) {
      saveForced.value = false
      notifySuccess(collecting.value ? 'Moved to your collection.' : isEditMode.value ? 'Saved.' : game.value.is_wishlist ? 'Added to your wishlist.' : 'Added to your collection.')
      useGameStore().refresh()
      const newId = res.data?.id
      const gamePage = `/game/${editId.value}`
      // Leave the form out of history, so Back from the game's page goes to where you were before the form, not
      // back into it. Edit opened from the game's page: step back to that page instead of stacking a second copy.
      if (isEditMode.value && String(window.history.state?.back || '').split(/[?#]/)[0] === gamePage) router.back()
      else router.replace(isEditMode.value ? gamePage : newId ? `/game/${newId}` : game.value.is_wishlist ? '/wishlist' : '/library')
    } else {
      const detail = res.data?.detail
      notifyError(detail?.message || detail || res.data?.error || 'Failed to save.')
    }
  } catch (e) {
    console.error('Failed to save:', e)
    notifyError('Failed to save.')
  } finally {
    saving.value = false
  }
}

function saveAnyway() {
  saveForced.value = true
  saveGame()
}

function cancel() {
  if (window.history.state?.back) router.back()
  else router.push(isEditMode.value ? `/game/${editId.value}` : '/library')
}

// ── Loading ────────────────────────────────────────────────────────────

async function loadPlatforms() {
  const res = await platformsApi.list()
  platforms.value = res.data || []
  if (!res.ok) notifyError('Failed to load platforms.')
}

async function loadGame(id) {
  const res = await gamesApi.get(id)
  if (!res.ok) {
    notifyError('Failed to load the item.')
    return
  }
  const data = res.data || {}
  const loaded = blankGame()
  for (const key of Object.keys(loaded)) {
    if (data[key] !== undefined && data[key] !== null) loaded[key] = data[key]
  }
  loaded.is_wishlist = !!data.is_wishlist
  wasWishlist.value = loaded.is_wishlist
  // From the Wishlist button on the item's page (?collect=1): you bought it, so it's going into the collection.
  if (route.query.collect === '1') loaded.is_wishlist = false
  game.value = loaded
  playSaved.value = parsePlayModes(data.play_modes)
  playForm.value = playFormFrom(playSaved.value)
  playTouched.value = false
  sourceCover.value = loaded.cover_url
  if (loaded.item_type === 'game' && loaded.igdb_id) loadEditPlatforms(loaded.igdb_id)
}

async function loadEditPlatforms(igdbId) {
  try {
    const res = await lookupApi.igdbGame(igdbId)
    const result = res.ok ? res.data?.result : null
    if (result) editResult.value = { source: 'igdb', ...result }
  } catch (e) {
    console.warn('IGDB lookup for platforms failed:', e)
  }
}

/** Opened from Search or Home with the game already chosen (?igdb_id=): straight to step 2. */
async function openIgdbGame(igdbId) {
  const res = await lookupApi.igdbGame(igdbId)
  const result = res.ok ? res.data?.result : null
  if (result) pick(result)
  return !!result
}

onMounted(async () => {
  await loadPlatforms()
  if (route.params.id) {
    isEditMode.value = true
    editId.value = route.params.id
    await loadGame(route.params.id)
    step.value = 'details'
    // From "Edit" under How it plays on the item's page: there now, and again once the box art above it has loaded
    // (it pushes the section down).
    if (route.hash === '#play-modes') {
      await nextTick()
      scrollToPlayModes()
      const stop = watch(boxScans, async () => {
        stop()
        await nextTick()
        scrollToPlayModes()
      })
      setTimeout(stop, 5000)
    }
    return
  }
  if (route.query.wishlist === '1') game.value.is_wishlist = true
  if (route.query.title) query.value = String(route.query.title)
  if (route.query.igdb_id && (await openIgdbGame(route.query.igdb_id))) return
  if (query.value) runSearch()
  else if (window.matchMedia?.('(hover: hover)').matches) findInput.value?.focus()
})

onUnmounted(() => {
  clearTimeout(scanTimer)
  stopCamera()
})

// ── Scanner (behind scannerFeatureEnabled) ─────────────────────────────

function openScanner() {
  scannerOpen.value = true
  scannerError.value = ''
  scannerMode.value = ''
  nextTick(() => startCamera())
}

function closeScanner() {
  scannerOpen.value = false
  stopCamera()
}

function stopCamera() {
  if (scanFrame) {
    cancelAnimationFrame(scanFrame)
    scanFrame = null
  }
  if (zxingControls && typeof zxingControls.stop === 'function') {
    zxingControls.stop()
    zxingControls = null
  }
  if (cameraStream) {
    cameraStream.getTracks().forEach(t => t.stop())
    cameraStream = null
  }
  if (scannerVideo.value) scannerVideo.value.srcObject = null
}

async function handleDetectedBarcode(rawValue) {
  const code = String(rawValue || '').replace(/\D+/g, '')
  if (!code) return
  closeScanner()
  query.value = code
  await lookupBarcode(code)
}

async function startCamera() {
  try {
    const isLocalhost = ['localhost', '127.0.0.1', '::1'].includes(window.location.hostname)
    if (!window.isSecureContext && !isLocalhost) {
      scannerError.value = 'Camera requires HTTPS. Open the app via https://... or use http://localhost for local testing.'
      return
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      scannerError.value = 'Camera API is not available in this browser.'
      return
    }
    cameraStream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } },
      audio: false,
    })
    scannerVideo.value.srcObject = cameraStream
    await scannerVideo.value.play()

    const formats = ['ean_13', 'ean_8', 'upc_a', 'upc_e', 'code_128', 'code_39']
    let supportsNative = false
    if (window.BarcodeDetector) {
      try {
        const supported = typeof window.BarcodeDetector.getSupportedFormats === 'function'
          ? await window.BarcodeDetector.getSupportedFormats()
          : formats
        supportsNative = formats.some(f => supported.includes(f))
      } catch {
        supportsNative = false
      }
    }

    if (supportsNative) {
      scannerMode.value = 'native scanner'
      const detector = new window.BarcodeDetector({ formats })
      const scan = async () => {
        if (!scannerOpen.value) return
        try {
          const raw = (await detector.detect(scannerVideo.value))?.[0]?.rawValue
          if (raw) return handleDetectedBarcode(raw)
        } catch {
          // Transient while frames warm up: keep scanning.
        }
        scanFrame = requestAnimationFrame(scan)
      }
      scanFrame = requestAnimationFrame(scan)
      return
    }

    scannerMode.value = 'zxing fallback'
    const { BrowserMultiFormatReader } = await import('@zxing/browser')
    zxingControls = await new BrowserMultiFormatReader().decodeFromStream(cameraStream, scannerVideo.value, result => {
      const raw = result?.getText?.() || ''
      if (raw) handleDetectedBarcode(raw)
    })
  } catch (e) {
    console.error('Scanner error:', e)
    scannerError.value = 'Camera access denied or unavailable.'
  }
}
</script>

<style scoped>
svg {
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
  flex-shrink: 0;
}

.add-page {
  max-width: 960px;
}

.add-head {
  margin-bottom: 1.25rem;
}

.add-head h1 {
  margin: 0;
}

.add-sub {
  margin: 0.25rem 0 0;
  font-size: 0.9rem;
}

/* ── Step 1 ── */

.find {
  display: flex;
  flex-direction: column;
  gap: 0.875rem;
  min-width: 0;
}

.type-row {
  align-self: flex-start;
}

.find-search input {
  padding-top: 0.8rem;
  padding-bottom: 0.8rem;
  font-size: 1rem;
  padding-right: 4.5rem;
}

.find-scan {
  position: absolute;
  right: 2.5rem;
  display: grid;
  place-items: center;
  width: 2rem;
  height: 2rem;
  border: 0;
  background: transparent;
  color: var(--text-muted);
  cursor: pointer;
}

.find-scan svg {
  width: 1.1rem;
  height: 1.1rem;
}

.source-row {
  margin-top: -0.25rem;
}

.find-status {
  margin: 0;
  font-size: 0.875rem;
}

.results {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(8.5rem, 1fr));
  gap: 1.25rem 0.875rem;
  transition: opacity 0.2s ease;
}

.results.stale {
  opacity: 0.55;
}

.result {
  display: flex;
  flex-direction: column;
  gap: 0.3rem;
  min-width: 0;
}

.result-cover {
  position: relative;
  aspect-ratio: 3 / 4;
  width: 100%;
  padding: 0;
  border-radius: 0.75rem;
  overflow: hidden;
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  display: grid;
  place-items: center;
  cursor: pointer;
  transition: transform 0.2s ease, border-color 0.2s ease;
  -webkit-tap-highlight-color: transparent;
}

.result-cover img,
.hero-cover img {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.result-cover:active {
  transform: scale(0.97);
}

@media (hover: hover) {
  .result-cover:hover {
    border-color: color-mix(in srgb, var(--primary) 60%, transparent);
    transform: translateY(-2px);
  }
}

.result-emoji {
  font-size: 2.25rem;
  opacity: 0.6;
}

.result-title {
  margin-top: 0.2rem;
  padding: 0;
  border: 0;
  background: none;
  color: var(--text);
  font: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  line-height: 1.3;
  text-align: left;
  cursor: pointer;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.result-line {
  margin: 0;
  font-size: 0.75rem;
  color: var(--text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
}

.chip {
  padding: 0.2rem 0.55rem;
  border-radius: 9999px;
  border: 1px solid var(--glass-border);
  background: var(--bg-lighter);
  color: var(--text);
  font: inherit;
  font-size: 0.7rem;
  font-weight: 500;
  line-height: 1.4;
  cursor: pointer;
  transition: border-color 0.2s ease, background-color 0.2s ease;
  -webkit-tap-highlight-color: transparent;
}

.chip:hover {
  border-color: color-mix(in srgb, var(--primary) 60%, transparent);
}

.chip.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #fff;
}

.find-foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
  margin-top: 0.5rem;
  padding-top: 1rem;
  border-top: 1px solid var(--glass-border);
  font-size: 0.875rem;
}

.notice {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.75rem 1rem;
  border-radius: 0.75rem;
  font-size: 0.875rem;
}

.notice-warn {
  background: rgba(245, 158, 11, 0.1);
  border: 1px solid rgba(245, 158, 11, 0.4);
}

.notice-actions {
  display: flex;
  gap: 0.5rem;
}

/* ── Step 2 ── */

.details {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  min-width: 0;
}

.details .card:hover {
  transform: none;
}

.hero {
  display: flex;
  gap: 1.25rem;
  align-items: flex-start;
}

.hero-cover-col {
  flex: 0 0 auto;
  width: 8.5rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
}

.hero-cover {
  position: relative;
  width: 100%;
  aspect-ratio: 3 / 4;
  border-radius: 0.75rem;
  overflow: hidden;
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
  display: grid;
  place-items: center;
}

.hero-cover-remove {
  position: absolute;
  top: 0.35rem;
  right: 0.35rem;
  display: grid;
  place-items: center;
  width: 1.6rem;
  height: 1.6rem;
  border: 0;
  border-radius: 9999px;
  background: rgba(0, 0, 0, 0.6);
  color: #fff;
  cursor: pointer;
}

.hero-cover-remove svg {
  width: 0.8rem;
  height: 0.8rem;
}

.hero-upload {
  width: 100%;
  justify-content: center;
}

.hero-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.hero-kicker {
  margin: 0;
  font-size: 0.75rem;
  font-weight: 600;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--primary);
}

.hero-title {
  margin: 0;
  font-size: 1.5rem;
  line-height: 1.2;
  overflow-wrap: anywhere;
}

.hero-line,
.hero-genre {
  margin: 0;
  font-size: 0.875rem;
  color: var(--text-muted);
}

.hero-desc {
  margin: 0.25rem 0 0;
  font-size: 0.875rem;
  line-height: 1.5;
  color: var(--text-muted);
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.hero-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.5rem;
}

.covers {
  min-width: 0;
}

.cover-strip {
  display: flex;
  gap: 0.75rem;
  overflow-x: auto;
  padding: 0.25rem 0.1rem 0.5rem;
  scrollbar-width: thin;
}

.cover-choice {
  flex: 0 0 auto;
  width: 5.5rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.35rem;
  padding: 0;
  border: 0;
  background: none;
  color: var(--text-muted);
  font: inherit;
  font-size: 0.7rem;
  cursor: pointer;
}

.cover-choice img {
  width: 100%;
  aspect-ratio: 3 / 4;
  object-fit: cover;
  border-radius: 0.5rem;
  border: 2px solid transparent;
  background: var(--bg-lighter);
}

.cover-choice.active {
  color: var(--text);
  font-weight: 600;
}

.cover-choice.active img {
  border-color: var(--primary);
}

.section {
  min-width: 0;
}

.section-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 0.875rem;
  font-size: 0.75rem;
}

.section-head h3 {
  margin: 0;
  font-size: 1rem;
}

.field-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(13rem, 1fr));
  column-gap: 1rem;
}

.field-grid > * {
  min-width: 0;
}

.field-grid .form-group {
  margin-bottom: 1rem;
}

.span-2 {
  grid-column: 1 / -1;
}

.platform-pick {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 0.75rem;
  margin-bottom: 1rem;
  font-size: 0.875rem;
}

.platform-pick .chip {
  font-size: 0.8rem;
  padding: 0.3rem 0.75rem;
}

.play-label {
  margin: 0.25rem 0 0.5rem;
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--text-muted);
}

.play-label ~ .play-label {
  margin-top: 1rem;
}

.play-chip {
  font-size: 0.8rem;
  padding: 0.3rem 0.75rem;
}

.play-counts {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 0.75rem;
}

.play-count {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}

.play-players {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  margin: 0;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.play-players input {
  width: 3.5rem;
  padding: 0.25rem 0.4rem;
  font-size: 0.8rem;
  text-align: center;
}

#play-modes {
  scroll-margin-top: 1rem;
}

.owned-toggle {
  align-self: flex-start;
}

.field-error {
  font-size: 0.75rem;
  color: var(--error);
  text-align: center;
}

/* Stays at the bottom of the screen while the form scrolls. */
.action-bar {
  position: sticky;
  bottom: 1rem;
  z-index: 5;
  display: flex;
  justify-content: flex-end;
  gap: 0.75rem;
  padding: 0.75rem;
  border-radius: 1rem;
  border: 1px solid var(--glass-border);
  background: color-mix(in srgb, var(--bg) 85%, transparent);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  box-shadow: var(--glass-shadow);
}

/* ── Scanner ── */

.scanner-overlay {
  position: fixed;
  inset: 0;
  background: rgba(2, 6, 23, 0.75);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 80;
  padding: 1rem;
}

.scanner-modal {
  width: min(560px, 100%);
  background: var(--bg-light);
  border: 1px solid var(--border);
  border-radius: 0.75rem;
  overflow: hidden;
}

.scanner-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.7rem 0.9rem;
  border-bottom: 1px solid var(--border);
  font-weight: 600;
}

.scanner-close {
  border: none;
  background: transparent;
  color: var(--text);
  cursor: pointer;
  font-size: 1rem;
}

.scanner-body {
  position: relative;
  aspect-ratio: 16 / 10;
  background: #000;
}

.scanner-video {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.scanner-reticle {
  position: absolute;
  inset: 18% 14%;
  border: 2px solid rgba(34, 197, 94, 0.9);
  border-radius: 0.5rem;
  box-shadow: 0 0 0 9999px rgba(0, 0, 0, 0.18);
  pointer-events: none;
}

.scanner-hint,
.scanner-error {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0.6rem;
  text-align: center;
  font-size: 0.82rem;
  padding: 0 0.75rem;
}

.scanner-hint {
  color: #d1d5db;
}

.scanner-error {
  color: #fca5a5;
}

@media (max-width: 768px) {
  .type-row {
    align-self: stretch;
  }

  .results {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 1rem 0.625rem;
  }

  .hero {
    gap: 1rem;
  }

  .hero-cover-col {
    width: 6.5rem;
  }

  .hero-title {
    font-size: 1.2rem;
  }

  .field-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    column-gap: 0.75rem;
  }

  .owned-toggle {
    align-self: stretch;
  }

  .owned-toggle .tb-seg {
    flex: 1;
  }

  /* Above the floating bottom bar, pinned to the screen the same way it is. Sticky placed it against the bottom of the
     page's scroll box instead, and on phone browsers with a bottom toolbar (Edge) that box runs on under the toolbar,
     so the buttons sank behind the bottom bar and couldn't be tapped. (The page's bottom padding leaves room for it.) */
  .action-bar {
    position: fixed;
    left: var(--container-padding, 1rem);
    right: var(--container-padding, 1rem);
    bottom: calc(var(--nav-bottom, 1rem) + 64px + 0.75rem);
    z-index: 100;
  }

  .action-bar {
    padding: 0.5rem;
    gap: 0.5rem;
  }

  .action-bar .btn {
    white-space: nowrap;
    padding-left: 1rem;
    padding-right: 1rem;
  }

  .action-bar .btn-primary {
    flex: 1;
  }
}

@media (max-width: 420px) {
  .results {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
