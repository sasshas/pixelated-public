<template>
  <div ref="rootEl" class="container">
    <div v-if="loading" class="loading">Loading...</div>

    <div v-else-if="!game" class="empty">
      <h3>Item not found</h3>
      <p class="mb-2">It may have been deleted.</p>
      <router-link to="/library" class="btn btn-secondary">Back to collection</router-link>
    </div>

    <div v-else class="detail-page">
      <!-- HERO: wide artwork across the top fading into the page, with the poster and title over its lower edge.
           Without artwork (none found yet, or not a game), the cover blurred and stretched takes its place. -->
      <header class="hero" :class="{ 'has-art': !!backdropSrc || backdropPending, 'art-pending': backdropPending }">
        <div class="hero-backdrop" aria-hidden="true">
          <img v-if="backdropSrc" :key="backdropSrc" :src="backdropSrc" alt="" class="hero-art" @error="backdropFailed = true" />
          <img v-else-if="currentCoverSrc" :src="currentCoverSrc" alt="" class="hero-blur" />
          <div class="hero-fade"></div>
        </div>
        <!-- The top right corner of the picture: Watch trailer (larger screens; on a phone it sits just above the title
             instead, below), then Edit and the more-actions menu as round glass buttons, level with Back. -->
        <div class="hero-corner">
          <button v-if="trailerKey" type="button" class="float-glass trailer-btn trailer-btn-wide" @click="openTrailer">
            <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.14v13.72a1 1 0 0 0 1.52.85l10.9-6.86a1 1 0 0 0 0-1.7L9.52 4.29A1 1 0 0 0 8 5.14Z" /></svg>
            Watch trailer
          </button>
          <router-link :to="`/edit/${game.id}`" class="float-glass float-round" aria-label="Edit" title="Edit">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" v-html="ICON.pencil" />
          </router-link>
          <ActionMenu label="More actions">
            <template #trigger="{ toggle, open }">
              <button
                type="button"
                class="float-glass float-round"
                aria-label="More actions"
                title="More actions"
                aria-haspopup="menu"
                :aria-expanded="open"
                @click="toggle"
              >
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true">
                  <circle cx="5" cy="12" r="1" /><circle cx="12" cy="12" r="1" /><circle cx="19" cy="12" r="1" />
                </svg>
              </button>
            </template>
            <template v-if="showPriceLinks">
              <div class="am-section">Prices</div>
              <button type="button" class="am-item" @click="openPriceBrowserSearch">
                <svg viewBox="0 0 24 24" aria-hidden="true" v-html="ICON.search" />Open in Price Browser
              </button>
              <a :href="ebayUrl" target="_blank" rel="noopener" class="am-item">
                <svg viewBox="0 0 24 24" aria-hidden="true" v-html="ICON.cart" />eBay sold listings
                <span class="am-ext"><svg viewBox="0 0 24 24" aria-hidden="true" v-html="ICON.external" /></span>
              </a>
              <a :href="priceChartingUrl" target="_blank" rel="noopener" class="am-item">
                <svg viewBox="0 0 24 24" aria-hidden="true" v-html="ICON.chart" />PriceCharting
                <span class="am-ext"><svg viewBox="0 0 24 24" aria-hidden="true" v-html="ICON.external" /></span>
              </a>
              <div class="am-sep" />
            </template>
            <div class="am-section">Refresh</div>
            <button type="button" class="am-item" :disabled="backdropFinding" @click="findBackdrop(false)">
              <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ 'am-spin': backdropFinding }" v-html="backdropFinding ? ICON.loader : ICON.image" />
              {{ backdropFinding ? 'Looking up background…' : 'Background' }}
            </button>
            <button type="button" class="am-item" :disabled="scoresFinding" @click="findScores(false)">
              <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ 'am-spin': scoresFinding }" v-html="scoresFinding ? ICON.loader : ICON.star" />
              {{ scoresFinding ? 'Looking up scores…' : 'Scores' }}
            </button>
            <button type="button" class="am-item" :disabled="trailerFinding" @click="findTrailer(false)">
              <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ 'am-spin': trailerFinding }" v-html="trailerFinding ? ICON.loader : ICON.clapper" />
              {{ trailerFinding ? 'Looking up trailer…' : 'Trailer' }}
            </button>
            <button type="button" class="am-item" :disabled="timeToBeatFinding" @click="findTimeToBeat(false)">
              <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ 'am-spin': timeToBeatFinding }" v-html="timeToBeatFinding ? ICON.loader : ICON.timer" />
              {{ timeToBeatFinding ? 'Looking up times…' : 'Time to beat' }}
            </button>
            <button type="button" class="am-item" :disabled="ageRatingFinding" @click="findAgeRating(false)">
              <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ 'am-spin': ageRatingFinding }" v-html="ageRatingFinding ? ICON.loader : ICON.shield" />
              {{ ageRatingFinding ? 'Looking up rating…' : 'Age rating' }}
            </button>
            <button type="button" class="am-item" :disabled="playModesFinding" @click="findPlayModes(false)">
              <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ 'am-spin': playModesFinding }" v-html="playModesFinding ? ICON.loader : ICON.users" />
              {{ playModesFinding ? 'Looking up how it plays…' : 'How it plays' }}
            </button>
            <button type="button" class="am-item" :disabled="walkthroughFinding" @click="findWalkthrough(false)">
              <svg viewBox="0 0 24 24" aria-hidden="true" :class="{ 'am-spin': walkthroughFinding }" v-html="walkthroughFinding ? ICON.loader : ICON.book" />
              {{ walkthroughFinding ? 'Looking up walkthrough…' : 'Walkthrough' }}
            </button>
            <div class="am-sep" />
            <button type="button" class="am-item am-danger" @click="deleteGame">
              <svg viewBox="0 0 24 24" aria-hidden="true" v-html="ICON.trash" />Delete item
            </button>
          </ActionMenu>
        </div>
        <div class="hero-content">
        <div class="hero-poster">
          <!-- The cover tapped in a grid grows into this one, and shrinks back into its card on Back
               (utils/viewTransitions.js). The picture itself carries the name, sized to the image, so the poster
               lands exactly on it; with no picture, the box does. -->
          <div class="cover-large hero-target" :style="currentCoverSrc ? undefined : HERO_STYLE">
            <img
              v-if="currentCoverSrc"
              :src="currentCoverSrc"
              :alt="`Cover of ${game.title}`"
              class="cover-image"
              :style="HERO_STYLE"
              @error="onDetailCoverError"
            />
            <span v-else class="cover-emoji" aria-hidden="true">{{ coverEmoji(game.item_type) }}</span>
          </div>

          <input
            ref="coverFileInput"
            type="file"
            accept="image/*"
            capture="environment"
            hidden
            @change="onCoverFileSelected"
          />
          <details class="menu cover-menu">
            <summary
              class="btn btn-secondary menu-trigger cover-menu-trigger"
              :class="{ disabled: coverBusy }"
              :aria-label="coverBusyLabel || 'Cover and artwork'"
            >
              <span aria-hidden="true">{{ coverBusy ? '⏳' : '📷' }}</span>
              <span class="cover-menu-label">{{ coverBusyLabel || 'Cover & artwork' }}</span>
              <span class="chevron" aria-hidden="true">▾</span>
            </summary>
            <div class="menu-list" @click="closeMenus()">
              <button type="button" class="menu-item" :disabled="coverBusy" @click="triggerCoverUpload">📷 Upload photo…</button>
              <button type="button" class="menu-item" :disabled="coverBusy" @click="openCoverGallery">🖼 Choose from console gallery…</button>
              <hr class="menu-divider" />
              <button type="button" class="menu-item" :disabled="coverBusy" @click="enrichCover">🪄 Auto-fetch cover</button>
              <button type="button" class="menu-item" :disabled="coverBusy" @click="useConsolePlaceholder">📦 Use console logo</button>
              <template v-if="game.cover_url && !isSvgDataCover(game.cover_url)">
                <button type="button" class="menu-item text-danger" :disabled="coverBusy" @click="removeCover">✕ Remove cover</button>
              </template>
              <hr class="menu-divider" />
              <button type="button" class="menu-item" :disabled="coverBusy" @click="findBackdrop(false)">🌄 Find background artwork</button>
              <button v-if="game.backdrop_url" type="button" class="menu-item text-danger" :disabled="coverBusy" @click="removeBackdrop">
                ✕ Remove background artwork
              </button>
            </div>
          </details>
          <p v-if="coverUploadError" class="inline-error">{{ coverUploadError }}</p>
        </div>

        <div class="hero-info">
          <div class="hero-heading">
            <div class="hero-title-wrap">
              <!-- Watch trailer on a phone: always the same distance above the title, however many lines the title
                   takes. -->
              <button v-if="trailerKey" type="button" class="float-glass trailer-btn trailer-btn-phone" @click="openTrailer">
                <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.14v13.72a1 1 0 0 0 1.52.85l10.9-6.86a1 1 0 0 0 0-1.7L9.52 4.29A1 1 0 0 0 8 5.14Z" /></svg>
                Watch trailer
              </button>
              <h1 class="hero-title">{{ game.title }}</h1>
            </div>
            <!-- The Australian Classification mark, then the release date and how long it takes to beat, each after
                 its icon, as under the title on Popcornhour (calendar and clock icons from Lucide, which Popcornhour
                 uses). -->
            <div v-if="ageRating || releasedLabel || playtimeLabel" class="hero-icons">
              <img v-if="ageRatingMark" :src="ageRatingMark" :alt="ageRatingLabel" :title="ageRatingLabel" class="age-rating-mark" />
              <span v-else-if="ageRating" class="age-rating-text" :title="ageRatingLabel">{{ ageRating }}</span>
              <span v-if="releasedLabel" class="hero-icon-item">
                <svg class="hero-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M8 2v4" /><path d="M16 2v4" /><rect width="18" height="18" x="3" y="4" rx="2" /><path d="M3 10h18" />
                </svg>
                <span class="sr-only">Released </span>{{ releasedLabel }}
              </span>
              <span v-if="playtimeLabel" class="hero-icon-item" :title="playtimeTitle">
                <svg class="hero-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <circle cx="12" cy="12" r="10" /><path d="M12 6v6l4 2" />
                </svg>
                <span class="sr-only">Time to beat </span>{{ playtimeLabel }}
              </span>
            </div>
            <p v-if="makers.length" class="hero-byline">
              by <template v-for="(name, i) in makers" :key="name"><span v-if="i">, </span><router-link :to="companyLink(name)" class="maker-link">{{ name }}</router-link></template>
            </p>
            <!-- Phones only: the key facts beside the poster, in place of the byline and platform row.
                 The platform speaks for itself, so its label is only for screen readers. The developer and publisher
                 open everything else in the collection by that company, as Popcornhour's "Directed by" opens the
                 director's page. -->
            <dl v-if="headingFacts.length" class="hero-meta">
              <div v-for="row in headingFacts" :key="row.label" class="hero-meta-row">
                <dt :class="{ 'sr-only': row.bare }">{{ row.label }}</dt>
                <dd>
                  <router-link v-if="row.company" :to="companyLink(row.value)" class="maker-link">{{ row.value }}</router-link>
                  <template v-else>{{ row.value }}</template>
                </dd>
              </div>
            </dl>
          </div>

          <div v-if="genres.length" class="genre-pills">
            <span v-for="name in genres" :key="name" class="genre-pill">{{ name }}</span>
          </div>

          <!-- Review scores (looked up once from Metacritic, IGDB, RAWG and OpenCritic); hover for what each one is. -->
          <!-- While a game's scores are first looked up, empty pills hold the row's place (as on Steelbook), so the page
               below doesn't jump down when they arrive. -->
          <div v-if="scorePills.length" class="score-bar">
            <component
              :is="pill.url ? 'a' : 'span'"
              v-for="pill in scorePills"
              :key="pill.key"
              class="score-pill"
              :class="{ linked: !!pill.url }"
              :href="pill.url || undefined"
              :target="pill.url ? '_blank' : undefined"
              :rel="pill.url ? 'noopener' : undefined"
              :title="pill.title"
            >
              <img v-if="pill.logo" :src="pill.logo" :alt="pill.name" class="score-logo" />
              <span v-else class="score-badge" :class="`score-badge-${pill.key}`">{{ pill.name }}</span>
              <span class="score-value">{{ pill.value }}<span v-if="pill.suffix" class="score-suffix">{{ pill.suffix }}</span></span>
            </component>
          </div>
          <div v-else-if="scoresPending" class="score-bar" aria-hidden="true">
            <span v-for="n in 3" :key="n" class="score-pill ghost">
              <span class="score-logo"></span>
              <span class="score-value">00</span>
            </span>
          </div>

          <!-- The two big buttons under a show's title on Popcornhour. On the wishlist: Wishlist (tap to take it off)
               and Add to collection (the edit form, for the platform you bought it on). In the collection: In
               collection (tap to remove it) and Status (games only), where you are with it. -->
          <div v-if="isWishlist" class="track-bar">
            <button type="button" class="track-btn on" aria-pressed="true" :disabled="trackSaving" @click="removeFromWishlist">
              <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                <path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z" />
              </svg>
              Wishlist
            </button>
            <router-link :to="{ path: `/edit/${game.id}`, query: { collect: '1' } }" class="track-btn primary">
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M5 12h14" /><path d="M12 5v14" /></svg>
              Add to collection
            </router-link>
          </div>
          <div v-else class="track-bar" :class="{ single: !playable }">
            <button type="button" class="track-btn on" :disabled="trackSaving" title="Remove from your collection" @click="removeFromCollection">
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M20 6 9 17l-5-5" /></svg>
              In collection
            </button>

            <details v-if="playable" class="menu status-menu">
              <summary class="track-btn" :class="{ on: !!currentStatus, disabled: trackSaving }" :aria-label="currentStatus ? `Status: ${currentStatus.label}` : 'Status'">
                <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                  <path v-for="d in (currentStatus || PLAY_STATUSES[0]).icon" :key="d" :d="d" />
                </svg>
                {{ currentStatus ? currentStatus.label : 'Status' }}
                <svg class="track-chevron" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg>
              </summary>
              <div class="menu-list menu-list-end status-list" @click="closeMenus()">
                <!-- Play next: queued within the Backlog (no status), in the order dragged on /play-next. -->
                <button
                  type="button"
                  class="menu-item status-item"
                  :class="{ active: queued }"
                  @click="queued ? setPlayNext(false) : setPlayNext(true)"
                >
                  <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path v-for="d in PLAY_NEXT.icon" :key="d" :d="d" /></svg>
                  {{ PLAY_NEXT.label }}
                  <svg v-if="queued" class="status-check" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                    <path d="M20 6 9 17l-5-5" />
                  </svg>
                </button>
                <hr class="menu-divider" />
                <button
                  v-for="s in PLAY_STATUSES"
                  :key="s.value"
                  type="button"
                  class="menu-item status-item"
                  :class="{ active: currentStatus?.value === s.value }"
                  @click="setPlayStatus(s.value)"
                >
                  <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path v-for="d in s.icon" :key="d" :d="d" /></svg>
                  {{ s.label }}
                  <svg v-if="currentStatus?.value === s.value" class="status-check" viewBox="0 0 24 24" fill="none" aria-hidden="true">
                    <path d="M20 6 9 17l-5-5" />
                  </svg>
                </button>
                <template v-if="currentStatus && !queued">
                  <hr class="menu-divider" />
                  <button type="button" class="menu-item status-item text-danger" @click="setPlayStatus('')">
                    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M18 6 6 18" /><path d="m6 6 12 12" /></svg>
                    Clear status
                  </button>
                </template>
              </div>
            </details>
          </div>

          <!-- How long to beat (looked up once from IGDB players' times, else HowLongToBeat's), with a link to HowLongToBeat. -->
          <!-- The same while the times are first looked up: the block is there from the start, its three times empty. -->
          <div v-if="!timeToBeatRows.length && timeToBeatPending" class="ttb ghost" aria-hidden="true">
            <h2 class="hero-overview-title">How long to beat</h2>
            <dl class="ttb-list">
              <div v-for="n in 3" :key="n" class="ttb-item">
                <dt>Main story</dt>
                <dd>00 h</dd>
              </div>
            </dl>
            <p class="ttb-source">From IGDB players' times</p>
          </div>
          <div v-if="timeToBeatRows.length" class="ttb">
            <h2 class="hero-overview-title">How long to beat</h2>
            <dl class="ttb-list">
              <div v-for="row in timeToBeatRows" :key="row.key" class="ttb-item" :title="row.title">
                <dt>{{ row.label }}</dt>
                <dd>{{ row.value }}</dd>
              </div>
            </dl>
            <p class="ttb-source">
              {{ timeToBeatSource }} ·
              <a :href="hltbUrl" target="_blank" rel="noopener">{{ timeToBeatFromHltb ? 'See on HowLongToBeat ↗' : 'Compare on HowLongToBeat ↗' }}</a>
            </p>
          </div>

          <!-- How it plays (looked up once from IGDB, for this copy's platform where IGDB has it, or set on the edit
               page): single player, couch and online co-op with their most players, then the perspective. -->
          <div v-if="playChips.length" class="plays">
            <h2 class="hero-overview-title">How it plays</h2>
            <PlayModeChips :modes="playModes" :genres="genres" />
            <p class="ttb-source">
              {{ playModesSource }} ·
              <router-link :to="`/edit/${game.id}#play-modes`">Edit</router-link>
            </p>
          </div>
          <div v-else-if="playModesPending" class="plays" aria-hidden="true">
            <h2 class="hero-overview-title">How it plays</h2>
            <PlayModeChips ghost />
          </div>

          <div v-if="formattedDescription" class="hero-overview">
            <h2 class="hero-overview-title">Overview</h2>
            <!-- formatDescriptionHtml escapes everything and only adds <a> and <br>, so this is safe to render. -->
            <div
              ref="descriptionEl"
              class="prose description-text"
              :class="{ clamped: !descriptionExpanded }"
              v-html="descriptionExpanded ? formattedDescription : descriptionPreview"
            ></div>
            <button
              v-if="descriptionClampable"
              type="button"
              class="link-btn mt-half"
              @click="descriptionExpanded = !descriptionExpanded"
            >{{ descriptionExpanded ? 'Show less' : 'Read more' }}</button>
          </div>

          <!-- The walkthrough in IGN's guide: its chapters in order, each linking to that chapter's page on IGN (some,
               like Red Dead Redemption 2's, have their missions listed under them too). Looked up once. -->
          <section v-if="walkthroughChapters.length" class="walkthrough" aria-labelledby="walkthrough-title">
            <h2 id="walkthrough-title" class="hero-overview-title">Walkthrough guide</h2>
            <ol class="wt-list">
              <li v-for="chapter in visibleChapters" :key="chapter.url" class="wt-chapter">
                <div class="wt-row">
                  <a :href="chapter.url" target="_blank" rel="noopener" class="wt-link">
                    <span v-if="!walkthroughSelfNumbered" class="wt-num">{{ chapter.number }}</span>
                    <span class="wt-title">{{ chapter.title }}</span>
                    <span class="wt-arrow" aria-hidden="true">↗</span>
                  </a>
                  <button
                    v-if="chapter.parts.length"
                    type="button"
                    class="wt-parts-toggle"
                    :aria-expanded="!!openChapters[chapter.url]"
                    @click="openChapters[chapter.url] = !openChapters[chapter.url]"
                  >
                    {{ chapter.parts.length }} parts
                    <svg class="wt-chevron" :class="{ open: openChapters[chapter.url] }" viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m6 9 6 6 6-6" /></svg>
                  </button>
                </div>
                <ul v-if="chapter.parts.length && openChapters[chapter.url]" class="wt-parts">
                  <li v-for="part in chapter.parts" :key="part.url">
                    <a :href="part.url" target="_blank" rel="noopener">{{ part.title }} <span aria-hidden="true">↗</span></a>
                  </li>
                </ul>
              </li>
            </ol>
            <button
              v-if="walkthroughChapters.length > WALKTHROUGH_PREVIEW"
              type="button"
              class="link-btn mt-half"
              @click="walkthroughExpanded = !walkthroughExpanded"
            >{{ walkthroughExpanded ? 'Show fewer chapters' : `Show all ${walkthroughChapters.length} chapters` }}</button>
            <p class="ttb-source">
              From IGN's {{ walkthrough.title || game.title }} guide ·
              <a :href="walkthrough.url" target="_blank" rel="noopener">Full walkthrough on IGN ↗</a> ·
              <button type="button" class="link-btn wt-change" @click="openWalkthroughPicker">Wrong guide?</button>
            </p>
          </section>

          <dl v-if="factRows.length" class="hero-facts" :class="{ 'desktop-only': factRows.every((row) => row.desktopOnly) }">
            <div v-for="row in factRows" :key="row.label" class="hero-fact" :class="{ 'desktop-only': row.desktopOnly }">
              <dt>{{ row.label }}</dt>
              <dd>
                <span v-for="tag in row.tags" :key="tag.text" class="fact-tag" :class="{ strong: tag.strong }" :title="tag.icon ? undefined : 'Region'">
                  <!-- Controller glyph before the platform name. -->
                  <svg
                    v-if="tag.icon === 'controller'"
                    class="fact-icon"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    stroke-width="1.8"
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    aria-hidden="true"
                  >
                    <path d="M7.5 7h9a4.5 4.5 0 0 1 4.4 3.6l.9 4.6a2.6 2.6 0 0 1-4.6 2.1L15.5 15h-7l-1.7 2.3a2.6 2.6 0 0 1-4.6-2.1l.9-4.6A4.5 4.5 0 0 1 7.5 7Z" />
                    <path d="M7.5 10v3M6 11.5h3" />
                    <circle cx="15.5" cy="10.5" r=".6" fill="currentColor" />
                    <circle cx="17.5" cy="12.5" r=".6" fill="currentColor" />
                  </svg>
                  <span v-if="!tag.icon && row.label === 'Platform'" class="sr-only">Region </span>{{ tag.text }}
                </span>
              </dd>
            </div>
          </dl>
        </div>
        </div>
      </header>

      <Teleport to="body">
        <!-- Phones: a round Back button floating over the artwork, top left, like Popcornhour. -->
        <button type="button" class="float-glass float-back" aria-label="Back" title="Back" @click="goBack">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M19 12H5" />
            <path d="m12 19-7-7 7-7" />
          </svg>
        </button>

        <!-- The trailer, over the page. Open while the address has ?trailer=1, so the phone's Back closes it. -->
        <div v-if="trailerOpen && trailerKey" class="trailer-overlay" role="dialog" aria-label="Trailer" @click="closeTrailer">
          <button type="button" class="trailer-close" aria-label="Close" title="Close" @click.stop="closeTrailer">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true">
              <path d="M18 6 6 18" />
              <path d="m6 6 12 12" />
            </svg>
          </button>
          <div class="trailer-frame" @click.stop>
            <iframe
              :src="`https://www.youtube-nocookie.com/embed/${encodeURIComponent(trailerKey)}?autoplay=1&rel=0`"
              title="Trailer"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowfullscreen
            ></iframe>
          </div>
        </div>

        <!-- A screenshot, large. Open while the address has ?shot=N, so the phone's Back closes it. -->
        <div v-if="openShotView" class="trailer-overlay" role="dialog" aria-label="Screenshot" @click="closeShot">
          <button type="button" class="trailer-close" aria-label="Close" title="Close" @click.stop="closeShot">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true">
              <path d="M18 6 6 18" />
              <path d="m6 6 12 12" />
            </svg>
          </button>
          <img :src="openShotView.shot.full" alt="" class="overlay-shot" @click.stop />
          <template v-if="extras.screenshots.length > 1">
            <button type="button" class="overlay-nav prev" aria-label="Previous screenshot" @click.stop="stepShot(-1)">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 18-6-6 6-6" /></svg>
            </button>
            <button type="button" class="overlay-nav next" aria-label="Next screenshot" @click.stop="stepShot(1)">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 18 6-6-6-6" /></svg>
            </button>
            <p class="overlay-count">{{ openShotView.index + 1 }} / {{ extras.screenshots.length }}</p>
          </template>
        </div>
      </Teleport>

      <!-- Current value, My copy, Market prices and Photos only show when switched on in Settings. -->
      <div v-if="hasDetailSections" class="detail-layout" :class="{ 'no-side': !show.photos }">
      <!-- PHOTOS: placed in the right-hand column by CSS; after everything else on phones. -->
      <aside v-if="show.photos" class="side-column">
        <section class="card section-card">
          <div class="section-head">
            <h2 class="section-title">Photos</h2>
            <span v-if="itemImages.length" class="section-count">{{ itemImages.length }}</span>
          </div>
          <div v-if="imagesLoading && !itemImages.length" class="text-muted small">Loading photos…</div>
          <div v-else class="photo-grid">
            <div v-for="img in itemImages" :key="img.id" class="photo">
              <button type="button" class="photo-open" :aria-label="'View photo'" @click="lightboxImage = img.image_url">
                <img :src="img.image_url" alt="" loading="lazy" />
              </button>
              <span v-if="img.is_primary" class="photo-badge">Cover</span>
              <div class="photo-actions">
                <button
                  v-if="!img.is_primary"
                  type="button"
                  class="icon-btn"
                  title="Use as cover"
                  aria-label="Use as cover"
                  @click="setPrimaryItemImage(img.id)"
                >★</button>
                <button
                  v-if="game.backdrop_url !== img.image_url"
                  type="button"
                  class="icon-btn"
                  title="Use as background"
                  aria-label="Use as background artwork"
                  @click="useAsBackdrop(img.image_url)"
                >🌄</button>
                <button type="button" class="icon-btn danger" title="Delete photo" aria-label="Delete photo" @click="deleteItemImage(img.id)">🗑</button>
              </div>
            </div>

            <input ref="galleryFileInput" type="file" accept="image/*" multiple hidden @change="onGalleryFileSelected" />
            <button type="button" class="photo-add" :disabled="galleryUploading" @click="triggerGalleryUpload">
              <span class="photo-add-icon">{{ galleryUploading ? '⏳' : '+' }}</span>
              <span>{{ galleryUploading ? 'Uploading' : 'Add' }}</span>
            </button>
          </div>
        </section>
      </aside>

      <div class="info-column">
        <!-- VALUE SUMMARY -->
        <section v-if="show.value" class="card value-strip" aria-label="Value">
          <div class="stat stat-primary">
            <span class="stat-label">{{ isWishlist ? 'Market value' : 'Current value' }}</span>
            <form v-if="valueEditing" class="value-edit" @submit.prevent="saveValueEdit">
              <span class="value-edit-prefix">$</span>
              <input
                ref="valueInput"
                v-model="valueDraft"
                class="value-edit-input"
                inputmode="decimal"
                aria-label="Current value in Australian dollars"
                placeholder="0.00"
              />
              <button type="submit" class="btn btn-primary btn-sm" :disabled="valueSaving">{{ valueSaving ? 'Saving…' : 'Save' }}</button>
              <button type="button" class="btn btn-secondary btn-sm" @click="valueEditing = false">Cancel</button>
            </form>
            <div v-else class="stat-row">
              <span class="stat-num">{{ price(currentValue) }}</span>
              <button type="button" class="link-btn" @click="startValueEdit">{{ currentValue == null ? 'Set value' : 'Edit' }}</button>
            </div>
          </div>

          <template v-if="isWishlist">
            <div v-if="maxPrice != null" class="stat">
              <span class="stat-label">Max price</span>
              <span class="stat-num">{{ price(maxPrice) }}</span>
            </div>
            <div v-if="maxPrice != null && currentValue != null" class="stat">
              <span class="stat-label">Budget</span>
              <span class="pl-pill" :class="currentValue <= maxPrice ? 'profit' : 'loss'">
                {{ currentValue <= maxPrice ? 'Within budget' : `${price(currentValue - maxPrice)} over` }}
              </span>
            </div>
          </template>
          <template v-else>
            <div v-if="purchasePrice != null" class="stat">
              <span class="stat-label">Paid</span>
              <span class="stat-num">{{ price(purchasePrice) }}</span>
            </div>
            <div v-if="gain != null" class="stat">
              <span class="stat-label">{{ gain >= 0 ? 'Gain' : 'Loss' }}</span>
              <span class="pl-pill" :class="gain >= 0 ? 'profit' : 'loss'">
                {{ gain >= 0 ? '↑' : '↓' }} {{ price(Math.abs(gain)) }}
                <span v-if="gainPct != null" class="pl-pct">{{ gainPct >= 0 ? '+' : '−' }}{{ Math.abs(gainPct).toFixed(0) }}%</span>
              </span>
            </div>
            <div v-if="quantity > 1 && currentValue != null" class="stat">
              <span class="stat-label">Total × {{ quantity }}</span>
              <span class="stat-num">{{ price(currentValue * quantity) }}</span>
            </div>
          </template>
        </section>

        <div v-if="metadataRows.length || showCopyCard" class="info-cards">
          <section v-if="metadataRows.length" class="card section-card">
            <h2 class="section-title">Details</h2>
            <dl class="details-grid">
              <div v-for="row in metadataRows" :key="row.label" class="detail-item" :class="{ wide: row.wide }">
                <dt>{{ row.label }}</dt>
                <dd>{{ row.value }}</dd>
              </div>
            </dl>
          </section>

          <section v-if="showCopyCard" class="card section-card">
            <h2 class="section-title">My copy</h2>
            <dl v-if="copyRows.length" class="details-grid">
              <div v-for="row in copyRows" :key="row.label" class="detail-item" :class="{ wide: row.wide, mono: row.mono }">
                <dt>{{ row.label }}</dt>
                <dd>{{ row.value }}</dd>
              </div>
            </dl>
            <p v-else class="empty-hint">
              Condition, purchase price and location aren't recorded. <router-link :to="`/edit/${game.id}`">Add them</router-link>
            </p>
          </section>
        </div>

        <section v-if="game.notes" class="card section-card">
          <h2 class="section-title">Notes</h2>
          <p class="prose notes-text">{{ game.notes }}</p>
        </section>

        <!-- MARKET PRICES -->
        <section v-if="show.prices" class="card section-card price-section">
          <div class="section-head">
            <h2 class="section-title">Market prices</h2>
            <div class="price-actions">
              <button type="button" class="btn btn-secondary btn-sm" :disabled="!!priceLoading" @click="checkPrice('pricecharting')">
                <span :class="{ spin: priceLoading === 'pricecharting' }">{{ priceLoading === 'pricecharting' ? '⏳' : '📊' }}</span>
                PriceCharting
              </button>
              <button type="button" class="btn btn-secondary btn-sm" :disabled="!!priceLoading" @click="checkPrice('ebay')">
                <span :class="{ spin: priceLoading === 'ebay' }">{{ priceLoading === 'ebay' ? '⏳' : '🛒' }}</span>
                eBay
              </button>
            </div>
          </div>

          <template v-if="latestPrice">
            <div class="price-tiles">
              <div
                v-for="tile in priceTiles"
                :key="tile.key"
                class="price-tile"
                :class="{ relevant: tile.relevant }"
                :title="tile.relevant ? 'Matches the completeness of your copy' : undefined"
              >
                <span class="p-label">{{ tile.label }}<span v-if="tile.relevant" class="p-yours"> · yours</span></span>
                <span class="p-val">{{ price(tile.value) }}</span>
                <span v-if="tile.delta" class="p-delta" :class="tile.delta > 0 ? 'up' : 'down'">
                  {{ tile.delta > 0 ? '↑' : '↓' }} {{ price(Math.abs(tile.delta)) }}
                </span>
              </div>
            </div>
            <p class="price-meta">
              Last checked {{ formatDate(latestPrice.fetched_at) }}
              <span :class="`source-pill source-${latestPrice.source}`">{{ sourceLabel(latestPrice.source) }}</span>
            </p>
          </template>

          <div v-if="priceError" class="notice notice-error">
            <span>{{ priceError }}</span>
            <button type="button" class="btn btn-secondary btn-sm" @click="openPriceBrowserSearch">🔎 Pick from price catalog</button>
          </div>

          <div v-if="marketSuggestion" class="notice notice-suggestion">
            <div>
              <div v-if="marketSuggestion.source === 'pricecharting'">
                📊 <strong>{{ price(marketSuggestion.market_price) }}</strong> on PriceCharting (loose)
                <div v-if="marketSuggestion.matched_title" class="notice-sub">
                  Matched “{{ marketSuggestion.matched_title }}”<span v-if="marketSuggestion.matched_platform"> ({{ marketSuggestion.matched_platform }})</span><span v-if="marketSuggestion.match_score != null"> · {{ formatMatchScore(marketSuggestion.match_score) }} confidence</span>
                </div>
              </div>
              <div v-else-if="marketSuggestion.source === 'ebay'">
                🛒 <strong>~{{ price(marketSuggestion.market_price) }}</strong> on eBay
                <div class="notice-sub">
                  Median of {{ marketSuggestion.sample_size }} listings, {{ price(marketSuggestion.price_min) }}–{{ price(marketSuggestion.price_max) }}
                </div>
              </div>
            </div>
            <div class="notice-actions">
              <button type="button" class="btn btn-primary btn-sm" :disabled="settingSuggestedValue" @click="setMarketSuggestionAsCurrentValue">
                {{ settingSuggestedValue ? 'Saving…' : 'Use as current value' }}
              </button>
              <button type="button" class="btn btn-secondary btn-sm" @click="marketSuggestion = null">Dismiss</button>
            </div>
          </div>

          <div v-if="rawgReference" class="notice">
            <div class="notice-sub">Reference links from RAWG:</div>
            <div class="link-row">
              <a v-if="rawgReference.rawg_url" :href="rawgReference.rawg_url" target="_blank" rel="noopener" class="btn btn-secondary btn-sm">
                🎮 RAWG page ↗
              </a>
              <a
                v-for="(storeLink, idx) in rawgReference.store_links"
                :key="`${storeLink.url}-${idx}`"
                :href="storeLink.url"
                target="_blank"
                rel="noopener"
                class="btn btn-secondary btn-sm"
              >{{ storeLink.name || 'Store' }} ↗</a>
            </div>
          </div>

          <div v-if="hasChart" class="price-chart-wrapper">
            <canvas ref="priceChartEl" aria-label="Price history chart" role="img"></canvas>
          </div>
          <p v-else-if="priceHistory.length === 1" class="text-muted small chart-hint">
            Check the price again later to see a trend.
          </p>
          <div v-else-if="!priceError && !marketSuggestion" class="empty-chart-state">
            <div class="icon" aria-hidden="true">📈</div>
            <h4>No prices yet</h4>
            <p>Check PriceCharting or eBay above to start tracking this item's value over time.</p>
          </div>

          <details class="advanced-price-tools">
            <summary>
              Price log &amp; manual entry
              <span v-if="priceHistory.length" class="section-count">{{ priceHistory.length }}</span>
            </summary>

            <form class="manual-entry" @submit.prevent="addManualEntry">
              <div class="manual-entry-label">Add a price you've seen</div>
              <div class="manual-entry-fields">
                <label class="manual-field">
                  <span class="p-label">Loose</span>
                  <input v-model="manualEntry.loose_price" type="number" step="0.01" min="0" inputmode="decimal" placeholder="—" />
                </label>
                <label class="manual-field">
                  <span class="p-label">CIB</span>
                  <input v-model="manualEntry.complete_price" type="number" step="0.01" min="0" inputmode="decimal" placeholder="—" />
                </label>
                <label class="manual-field">
                  <span class="p-label">New</span>
                  <input v-model="manualEntry.new_price" type="number" step="0.01" min="0" inputmode="decimal" placeholder="—" />
                </label>
                <button type="submit" class="btn btn-primary btn-sm" :disabled="manualSaving || !manualEntryValid">
                  {{ manualSaving ? 'Saving…' : '+ Add' }}
                </button>
              </div>
            </form>

            <ul v-if="priceHistory.length" class="price-log">
              <li v-for="entry in recentPriceEntries" :key="entry.id" class="price-log-row">
                <span class="price-log-date">{{ formatDate(entry.fetched_at) }}</span>
                <span :class="`source-pill source-${entry.source}`">{{ sourceLabel(entry.source) }}</span>
                <span class="price-log-values">{{ entryDisplayValue(entry) }}</span>
                <button
                  type="button"
                  class="icon-btn danger"
                  title="Delete entry"
                  aria-label="Delete price entry"
                  :disabled="deletingEntryId === entry.id"
                  @click="removePriceEntry(entry)"
                >✕</button>
              </li>
            </ul>
            <p v-if="priceHistory.length > recentPriceEntries.length" class="text-muted small">
              Showing the latest {{ recentPriceEntries.length }} of {{ priceHistory.length }}.
            </p>
          </details>
        </section>
      </div>
      </div>

      <!-- At the bottom, from the game's IGDB page (as on a game's page from Search): screenshots to scroll through,
           tap one to see it large; then similar games, each opening your item when you have it, else its IGDB page. -->
      <section v-if="extras.screenshots.length" class="strip-section" aria-labelledby="shots-title">
        <h2 id="shots-title" class="hero-overview-title">Screenshots</h2>
        <div class="shot-row">
          <button
            v-for="(shot, i) in extras.screenshots"
            :key="shot.full"
            type="button"
            class="shot"
            :aria-label="`Screenshot ${i + 1}`"
            @click="openShot(i)"
          >
            <img :src="shot.thumb" alt="" loading="lazy" decoding="async" />
          </button>
        </div>
      </section>

      <section v-if="similarGames.length" class="strip-section" aria-labelledby="similar-title">
        <h2 id="similar-title" class="hero-overview-title">More like this</h2>
        <div class="poster-row">
          <div v-for="g in similarGames" :key="g.igdb_id" class="poster" @click="markHeroPoster($event.currentTarget)">
            <div class="poster-cover" :data-hero="g.owned ? `game:${g.owned.id}` : `igdb:${g.igdb_id}`">
              <img v-if="g.cover_url" :src="g.cover_url" alt="" loading="lazy" decoding="async" />
              <span v-else class="poster-emoji">🎮</span>
            </div>
            <PosterScore :scores="g.owned?.scores" />
            <PosterOwned :owned="g.owned" />
            <PosterTime :time-to-beat="g.owned?.time_to_beat" />
            <h3 class="poster-title" :title="g.title">{{ g.title }}</h3>
            <p class="poster-line">{{ g.release_date ? g.release_date.slice(0, 4) : 'TBA' }}</p>
            <router-link :to="g.owned ? `/game/${g.owned.id}` : `/igdb/${g.igdb_id}`" class="poster-link" :aria-label="g.title" />
          </div>
        </div>
      </section>
    </div>

    <!-- CONSOLE GALLERY PICKER -->
    <div v-if="coverGalleryOpen" class="modal-backdrop" @click.self="closeCoverGallery">
      <div class="modal card" role="dialog" aria-modal="true" aria-label="Console gallery">
        <div class="modal-header">
          <strong>Console gallery</strong>
          <button type="button" class="icon-btn" aria-label="Close" @click="closeCoverGallery">✕</button>
        </div>
        <input v-model.trim="coverGalleryFilter" class="modal-search" placeholder="Filter gallery…" />
        <div v-if="coverGalleryLoading" class="text-muted">Loading gallery…</div>
        <div v-else-if="coverGalleryError" class="inline-error">{{ coverGalleryError }}</div>
        <div v-else-if="filteredCoverGalleryItems.length === 0" class="text-muted">No images found.</div>
        <div v-else class="cover-gallery-grid">
          <button
            v-for="item in filteredCoverGalleryItems"
            :key="item.url"
            type="button"
            class="cover-gallery-item"
            :disabled="coverGalleryApplying"
            @click="applyGalleryCover(item.url)"
          >
            <img :src="item.url" :alt="item.name || item.filename || 'Cover image'" loading="lazy" />
            <span>{{ item.name || item.filename }}</span>
          </button>
        </div>
      </div>
    </div>

    <!-- WALKTHROUGH PICKER: IGN guides that may be this game's, when its title finds none (or the wrong one). -->
    <div v-if="wtPicker.open" class="modal-backdrop" @click.self="closeWalkthroughPicker">
      <div class="modal card wt-picker" role="dialog" aria-modal="true" aria-labelledby="wt-picker-title">
        <div class="modal-header">
          <strong id="wt-picker-title">Choose a walkthrough</strong>
          <button type="button" class="icon-btn" aria-label="Close" @click="closeWalkthroughPicker">✕</button>
        </div>
        <form class="wt-picker-search" @submit.prevent="searchWalkthroughOptions(wtPicker.query)">
          <input
            v-model.trim="wtPicker.query"
            type="search"
            enterkeyhint="search"
            placeholder="Other name or IGN link"
            aria-label="Another name, or an IGN guide link"
          />
          <button type="submit" class="btn btn-secondary" :disabled="wtPicker.loading">Search</button>
        </form>
        <p v-if="wtPicker.loading" class="text-muted">Looking on IGN…</p>
        <p v-else-if="wtPicker.error" class="inline-error">{{ wtPicker.error }}</p>
        <p v-else-if="!wtPicker.options.length" class="text-muted">
          No IGN guide with a walkthrough found{{ wtPicker.searched ? ` for “${wtPicker.searched}”` : '' }}. Try another
          name, or find the guide on IGN and paste its link here.
        </p>
        <template v-else>
          <p class="text-muted wt-picker-hint">
            {{ wtPicker.searched ? `Guides for “${wtPicker.searched}”` : 'IGN guides that may be this one' }}:
          </p>
          <ul class="wt-list">
            <li v-for="option in wtPicker.options" :key="option.slug" class="wt-chapter">
              <div class="wt-row">
                <button
                  type="button"
                  class="wt-link wt-option"
                  :disabled="!!wtPicker.applying"
                  @click="chooseWalkthrough(option)"
                >
                  <span class="wt-title">
                    {{ option.title }}
                    <small class="wt-option-meta">
                      {{ wtPicker.applying === option.slug ? 'Saving…' : `${option.chapters} chapters · ign.com/wikis/${option.slug}` }}
                    </small>
                  </span>
                  <span v-if="walkthroughSlug === option.slug" class="wt-current">Current</span>
                </button>
                <a :href="option.url" target="_blank" rel="noopener" class="wt-parts-toggle" :aria-label="`Open ${option.title} on IGN`">IGN ↗</a>
              </div>
            </li>
          </ul>
        </template>
      </div>
    </div>

    <!-- PHOTO LIGHTBOX -->
    <div v-if="lightboxImage" class="modal-backdrop lightbox" @click="lightboxImage = null">
      <img :src="lightboxImage" alt="Photo" class="lightbox-img" />
      <button type="button" class="icon-btn lightbox-close" aria-label="Close" @click="lightboxImage = null">✕</button>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { gamesApi, igdbGamesApi, lookupApi, priceApi } from '../api'
import { money } from '../utils/money'
import { notifyError, notifySuccess } from '../composables/useNotifications'
import { coverEmoji, isSvgDataCover, makeFallbackCoverDataUrl, needsAutoCover } from '../utils/coverFallback'
import { useGameStore } from '../stores/useGameStore'
import { HERO_POSTER, markHeroPoster } from '../utils/viewTransitions'
import { igdbIdOf, ownedFinder } from '../utils/ownedGames'
import { loadUiPrefs } from '../utils/uiPreferences'
import { PLAY_NEXT, PLAY_STATUSES, isPlayNext, isPlayable, playStatusOf } from '../utils/playStatus'
import { parsePlayModes, playModeChips } from '../utils/playModes'
import ActionMenu from '../components/ActionMenu.vue'
import PlayModeChips from '../components/PlayModeChips.vue'
import PosterScore from '../components/PosterScore.vue'
import PosterOwned from '../components/PosterOwned.vue'
import PosterTime from '../components/PosterTime.vue'
import metacriticLogo from '../assets/ratings/metacritic.png'
import ignLogo from '../assets/ratings/ign.svg'
import gamespotLogo from '../assets/ratings/gamespot.svg'
import opencriticLogo from '../assets/ratings/opencritic.svg'
import rawgLogo from '../assets/ratings/rawg.png'
import markG from '../assets/classification/au-g.png'
import markPG from '../assets/classification/au-pg.png'
import markM from '../assets/classification/au-m.png'
import markMA15 from '../assets/classification/au-ma15.png'
import markR18 from '../assets/classification/au-r18.png'
import markX18 from '../assets/classification/au-x18.png'
import markCTC from '../assets/classification/au-ctc.png'
import {
  Chart,
  LineController,
  LineElement,
  PointElement,
  LinearScale,
  CategoryScale,
  Legend,
  Tooltip
} from 'chart.js'

Chart.register(LineController, LineElement, PointElement, LinearScale, CategoryScale, Legend, Tooltip)

const route = useRoute()
const router = useRouter()
const store = useGameStore()
const HERO_STYLE = { viewTransitionName: HERO_POSTER }
// Opened from the collection: the item is already in the store, so the page is drawn with it at once (and the
// tapped cover has a cover to grow into) while the full record is fetched. A copy, since this page edits it.
const cached = store.games.find((g) => String(g.id) === String(route.params.id))
const game = ref(cached ? { ...cached } : null)
const loading = ref(!cached)

const rootEl = ref(null)
const priceChartEl = ref(null)
const coverFileInput = ref(null)
const galleryFileInput = ref(null)
const valueInput = ref(null)
const descriptionEl = ref(null)

const enriching = ref(false)
const placeholderApplying = ref(false)
const coverUploading = ref(false)
const coverUploadError = ref('')
const coverHasError = ref(false)
const coverAutoFixing = ref(false)
const coverAutoEnrichTried = ref(false)

const coverGalleryOpen = ref(false)
const coverGalleryLoading = ref(false)
const coverGalleryApplying = ref(false)
const coverGalleryError = ref('')
const coverGalleryFilter = ref('')
const coverGalleryItems = ref([])

const itemImages = ref([])
const imagesLoading = ref(false)
const galleryUploading = ref(false)
const lightboxImage = ref(null)

/** Which price source is being checked ('pricecharting' | 'ebay'), or null. */
const priceLoading = ref(null)
const priceHistory = ref([])
const priceError = ref('')
const marketSuggestion = ref(null)
const rawgReference = ref(null)
const settingSuggestedValue = ref(false)
const manualEntry = ref({ loose_price: '', complete_price: '', new_price: '' })
const manualSaving = ref(false)
const deletingEntryId = ref(null)

const valueEditing = ref(false)
const valueDraft = ref('')
const valueSaving = ref(false)
const descriptionExpanded = ref(false)

let chartInstance = null

const PRICE_KEYS = [
  { key: 'loose', field: 'loose_price', label: 'Loose' },
  { key: 'complete', field: 'complete_price', label: 'CIB' },
  { key: 'new', field: 'new_price', label: 'New' }
]
const SOURCE_LABELS = { pricecharting: 'PriceCharting', ebay: 'eBay', manual: 'Manual' }

// ── Helpers ─────────────────────────────────────────────────────────────────────────────────────

/** A finite number, or null for null / '' / garbage. */
function num(value) {
  if (value == null || value === '') return null
  const n = Number(typeof value === 'string' ? value.replace(',', '.') : value)
  return Number.isFinite(n) ? n : null
}

function price(value) {
  const n = num(value)
  if (n == null) return '—'
  return money(n)
}

function parseDate(dt) {
  if (!dt) return null
  // SQLite CURRENT_TIMESTAMP is "YYYY-MM-DD HH:MM:SS" — replace space with T for valid ISO 8601
  const d = new Date(typeof dt === 'string' ? dt.replace(' ', 'T') : dt)
  return isNaN(d.getTime()) ? null : d
}

function formatDate(dt) {
  const d = parseDate(dt)
  if (!d) return dt ? String(dt) : ''
  return d.toLocaleDateString('en-AU', { day: '2-digit', month: '2-digit', year: 'numeric' })
}

/** Full dates are shown like the rest of the page; a bare year (or anything else) as it was entered. */
function formatLooseDate(value) {
  return /^\d{4}-\d{2}-\d{2}/.test(String(value || '')) ? formatDate(value) : String(value)
}

function formatChartDate(dt) {
  const d = parseDate(dt)
  if (!d) return String(dt || '')
  const dd = String(d.getDate()).padStart(2, '0')
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const yy = String(d.getFullYear()).slice(-2)
  return `${dd}.${mm}.${yy}`
}

function formatMatchScore(value) {
  const n = num(value)
  if (n == null) return 'n/a'
  return `${Math.max(0, Math.min(100, Math.round(n * 100)))}%`
}

function sourceLabel(source) {
  return SOURCE_LABELS[source] || source
}

function normalizeSearch(value) {
  return String(value || '').trim().toLowerCase()
}

/** A readable message from an API error response (FastAPI details can be strings, objects or lists). */
function errorMessage(res, fallback) {
  const data = res?.data || {}
  const detail = data.detail
  if (typeof detail === 'string') return detail
  if (detail && typeof detail.message === 'string') return detail.message
  if (Array.isArray(detail) && typeof detail[0]?.msg === 'string') return detail[0].msg
  if (typeof data.error === 'string') return data.error
  return fallback
}

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')
}

function decodeHtmlEntities(input) {
  // A <textarea> only decodes entities; it never parses tags or runs anything.
  const area = document.createElement('textarea')
  area.innerHTML = String(input || '')
  return area.value
}

/**
 * Descriptions come from users and from RAWG (which sends HTML). Keep paragraphs, line breaks and links, drop every
 * other tag, and escape the rest, so nothing in a description can run script on this page.
 */
function formatDescriptionHtml(input) {
  let text = String(input || '')
  if (!text.trim()) return ''

  text = text
    .replace(/<a\b[^>]*href=(["'])(https?:\/\/[^"']+)\1[^>]*>([\s\S]*?)<\/a>/gi, (_m, _q, href, label) => {
      const clean = label.replace(/<[^>]*>/g, '').trim()
      return clean && clean !== href ? `[${clean}](${href})` : href
    })
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/<\/(p|div|h[1-6])>/gi, '\n\n')
    .replace(/<li[^>]*>/gi, '\n• ')
    .replace(/<[^>]*>/g, '')
  text = decodeHtmlEntities(text)
    .replace(/[ \t]+\n/g, '\n')
    .replace(/\n{3,}/g, '\n\n')
    .trim()
  if (!text) return ''

  const linkRe = /\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s<]+[^\s<.,;:!?)\]'"])/g
  let html = ''
  let last = 0
  for (const m of text.matchAll(linkRe)) {
    html += escapeHtml(text.slice(last, m.index))
    const href = m[2] || m[3]
    const label = m[1] || m[3]
    html += `<a href="${escapeHtml(href)}" target="_blank" rel="noopener noreferrer">${escapeHtml(label)}</a>`
    last = m.index + m[0].length
  }
  html += escapeHtml(text.slice(last))
  return html.replace(/\n/g, '<br>')
}

// ── Derived state ───────────────────────────────────────────────────────────────────────────────

const isWishlist = computed(() => !!game.value?.is_wishlist)
// The Status button is for games only (a console or a figure isn't played through).
const playable = computed(() => isPlayable(game.value))
// Queued to play next: shown on the button as if a status, though the game is still in the Backlog.
const queued = computed(() => isPlayNext(game.value))
const currentStatus = computed(() =>
  queued.value ? PLAY_NEXT : PLAY_STATUSES.find(s => s.value === playStatusOf(game.value)) || null
)

/** Which optional cards to show (Settings → Appearance); all off unless switched on. */
const show = loadUiPrefs().detailSections
/** The price links in the ⋮ menu (Price Browser, eBay, PriceCharting); off unless switched on in Settings. */
const showPriceLinks = loadUiPrefs().priceLinks

/** Line icons for Edit and the more-actions menu (Lucide's, which Popcornhour uses), as SVG markup. */
const ICON = {
  pencil:
    '<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/><path d="m15 5 4 4"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  cart: '<circle cx="8" cy="21" r="1"/><circle cx="19" cy="21" r="1"/><path d="M2.05 2.05h2l2.66 12.42a2 2 0 0 0 2 1.58h9.78a2 2 0 0 0 1.95-1.57l1.65-7.43H5.12"/>',
  chart: '<path d="M22 7 13.5 15.5 8.5 10.5 2 17"/><path d="M16 7h6v6"/>',
  external: '<path d="M7 7h10v10"/><path d="M7 17 17 7"/>',
  star: '<path d="M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.123 2.123 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.123 2.123 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.122 2.122 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.122 2.122 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.122 2.122 0 0 0 1.597-1.16z"/>',
  clapper:
    '<path d="M20.2 6 3 11l-.9-2.4c-.3-1.1.3-2.2 1.3-2.5l13.5-4c1.1-.3 2.2.3 2.5 1.3Z"/><path d="m6.2 5.3 3.1 3.9"/><path d="m12.4 3.4 3.1 4"/><path d="M3 11h18v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/>',
  timer: '<path d="M10 2h4"/><path d="m12 14 3-3"/><circle cx="12" cy="14" r="8"/>',
  shield:
    '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
  book: '<path d="M12 7v14"/><path d="M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4 4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3 3 3 0 0 0-3-3z"/>',
  trash:
    '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><path d="M10 11v6"/><path d="M14 11v6"/>',
  loader: '<path d="M21 12a9 9 0 1 1-6.219-8.56"/>',
  image:
    '<rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/>',
  users:
    '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>'
}
const currentValue = computed(() => num(game.value?.current_value))
const purchasePrice = computed(() => num(game.value?.purchase_price))
const maxPrice = computed(() => num(game.value?.wishlist_max_price))
const quantity = computed(() => num(game.value?.quantity) ?? 1)
const gain = computed(() =>
  currentValue.value != null && purchasePrice.value != null ? currentValue.value - purchasePrice.value : null
)
const gainPct = computed(() => (gain.value != null && purchasePrice.value > 0 ? (gain.value / purchasePrice.value) * 100 : null))

const metadataRows = computed(() => {
  const g = game.value || {}
  // Release date, genre, developer and publisher are shown in the hero.
  return [
    { label: 'Character', value: g.character_name },
    { label: 'Series', value: g.series_name },
    { label: 'Scale', value: g.scale },
    { label: 'Funko #', value: g.funko_number },
    { label: 'Format', value: g.vinyl_format }
  ].filter((row) => row.value)
})

const copyRows = computed(() => {
  const g = game.value || {}
  return [
    { label: 'Condition', value: g.condition },
    { label: 'Completeness', value: g.completeness },
    { label: 'Quantity', value: quantity.value > 1 ? String(quantity.value) : null },
    { label: 'Location', value: g.location },
    { label: 'Purchased', value: g.purchase_date && formatLooseDate(g.purchase_date) },
    { label: 'Barcode', value: g.barcode, wide: true, mono: true }
  ].filter((row) => row.value)
})

const latestPrice = computed(() => priceHistory.value[0] ?? null)
const recentPriceEntries = computed(() => priceHistory.value.slice(0, 10))
const hasChart = computed(() => priceHistory.value.length >= 2)

function relevantKey() {
  const c = (game.value?.completeness || '').toLowerCase()
  if (c.includes('new') || c.includes('sealed')) return 'new'
  if (c.includes('cib') || c.includes('complete') || c.includes('box')) return 'complete'
  return 'loose'
}

const priceTiles = computed(() => {
  const history = priceHistory.value
  const relevant = relevantKey()
  return PRICE_KEYS.map(({ key, field, label }) => {
    const value = num(history[0]?.[field])
    // Change since the previous check that had this price.
    let delta = null
    if (value != null) {
      const prev = history.slice(1).map((e) => num(e[field])).find((v) => v != null)
      if (prev != null && Math.abs(value - prev) >= 0.005) delta = value - prev
    }
    return { key, label, value, delta, relevant: key === relevant }
  })
})

const formattedDescription = computed(() => formatDescriptionHtml(game.value?.description || ''))
/** The collapsed overview runs paragraphs together, so its few lines are all text rather than blank breaks. */
const descriptionPreview = computed(() => formattedDescription.value.replace(/(<br>)+/g, ' '))
/** True when the collapsed overview hides some of its text (so "Read more" is worth showing). */
const descriptionClampable = ref(false)

function measureDescription() {
  const el = descriptionEl.value
  if (!el || descriptionExpanded.value) return
  descriptionClampable.value = el.scrollHeight > el.clientHeight + 1
}

watch(formattedDescription, () => nextTick(measureDescription), { immediate: true })

/** Look up an overview for a game that has none (IGDB's summary, else RAWG's), once: the server saves "" when neither
 *  has one. Quiet whatever it finds, like the page's other first lookups. */
async function findOverview() {
  if (!game.value) return
  try {
    const res = await gamesApi.findOverview(route.params.id)
    if (res.ok && !res.data?.retry && game.value) {
      const found = res.data?.description ?? ''
      game.value.description = found
      store.updateGame({ id: game.value.id, description: found })
    }
  } catch (e) {
    console.error('Overview lookup failed:', e)
  }
}

/** "by Rovio, Activision": developer and publisher, once each. */
const makers = computed(() => {
  const g = game.value || {}
  return [...new Set([g.developer, g.publisher].map((v) => String(v || '').trim()).filter(Boolean))]
})

/** The collection, showing only what this company developed or published. */
function companyLink(name) {
  return { path: '/collection', query: { company: name } }
}

/** "16 Aug 2013" for a full date; a bare year or anything else as entered. */
const releasedLabel = computed(() => {
  const raw = String(game.value?.release_date || '').trim()
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(raw)
  if (!m) return raw
  return new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])).toLocaleDateString('en-GB', {
    day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'
  })
})

/** Beside the poster on a phone, under the date and time: platform (no visible label), developer, publisher. */
const headingFacts = computed(() => {
  const g = game.value || {}
  return [
    // The copy's region rides along after the platform: "PlayStation 2 · PAL".
    { label: 'Platform', value: [g.platform_name, g.region].map((v) => String(v || '').trim()).filter(Boolean).join(' · '), bare: true },
    { label: 'Developed by', value: g.developer, company: true },
    { label: 'Published by', value: g.publisher, company: true }
  ]
    .map((row) => ({ ...row, value: String(row.value || '').trim() }))
    .filter((row) => row.value)
})

/** The genre pills above the overview. */
/** IGDB's genre names that read badly as a pill: "Platform" looks like the console, not the genre. */
const GENRE_NAMES = { platform: 'Platformer' }

const genres = computed(() => [
  ...new Set(
    String(game.value?.genre || '')
      .split(/[,/|]/)
      .map((s) => s.trim())
      .filter(Boolean)
      .map((s) => GENRE_NAMES[s.toLowerCase()] || s)
  )
])

/** The labelled row under the overview on a desktop: the platform, then the copy's region beside it ("PAL"), since
 *  the region qualifies the platform. */
const showCopyCard = computed(() => !!show.copy && (!isWishlist.value || copyRows.value.length > 0))

// Whether anything goes in the value / details / prices / photos area. When nothing does, it isn't rendered,
// so it doesn't leave an empty gap between the hero and the screenshots.
const hasDetailSections = computed(() =>
  !!(show.photos || show.value || show.prices || game.value?.notes || metadataRows.value.length || showCopyCard.value)
)

const factRows = computed(() => {
  const g = game.value || {}
  const platform = String(g.platform_name || '').trim()
  const region = String(g.region || '').trim()
  return [
    {
      label: platform ? 'Platform' : 'Region',
      tags: [
        platform && { text: platform, strong: true, icon: 'controller' },
        region && { text: region }
      ].filter(Boolean),
      desktopOnly: true
    }
  ].filter((row) => row.tags.length)
})

// ── Review scores ───────────────────────────────────────────────────────────────────────────────

/** The saved scores: null when never looked up, {} when looked up and none found. */
const scores = computed(() => {
  const raw = game.value?.scores
  if (raw == null || raw === '') return null
  if (typeof raw === 'object') return raw
  try {
    const parsed = JSON.parse(raw)
    return parsed && typeof parsed === 'object' ? parsed : {}
  } catch {
    return {}
  }
})

const counted = (n, what) => (n ? `, ${Number(n).toLocaleString()} ${what}` : '')

/** "9", "8.5": an outlet's score without a needless ".0". */
const trimScore = (n) => String(Math.round(Number(n) * 10) / 10)

/** IGN's or GameSpot's own review score ({ score, out_of, url }), as a pill that links to the review. */
function outletPill(key, name, logo, review) {
  if (!review?.score) return null
  const outOf = review.out_of && review.out_of !== 100 ? `/${trimScore(review.out_of)}` : ''
  return {
    key,
    name,
    logo,
    value: trimScore(review.score),
    suffix: outOf,
    url: review.url || null,
    title: `${name} review: ${trimScore(review.score)}${outOf || ' out of 100'}${review.url ? ' (opens the review)' : ''}`
  }
}

/** One pill per source, like Popcornhour's ratings bar: Metacritic, IGN, GameSpot, OpenCritic, then IGDB (only
 *  when there's no Metacritic or OpenCritic average, as it's a third critics' average) and RAWG players. */
const scorePills = computed(() => {
  const s = scores.value || {}
  const pills = []
  if (s.metacritic) {
    pills.push({
      key: 'metacritic',
      name: 'Metacritic',
      logo: metacriticLogo,
      value: Math.round(s.metacritic),
      url: s.metacritic_url || null,
      title: `Metacritic Metascore${counted(s.metacritic_count, 'reviews')}${s.metacritic_url ? ' (opens Metacritic)' : ''}`
    })
  }
  pills.push(outletPill('ign', 'IGN', ignLogo, s.ign), outletPill('gamespot', 'GameSpot', gamespotLogo, s.gamespot))
  if (s.opencritic) {
    pills.push({
      key: 'opencritic',
      name: 'OpenCritic',
      logo: opencriticLogo,
      value: Math.round(s.opencritic),
      url: s.opencritic_url || null,
      title: `OpenCritic Top Critic Average${s.opencritic_tier ? ` (${s.opencritic_tier})` : ''}`
    })
  }
  if ((s.igdb_critics || s.igdb_users) && !s.metacritic && !s.opencritic) {
    const lines = []
    if (s.igdb_critics) lines.push(`Critics ${Math.round(s.igdb_critics)}%${counted(s.igdb_critics_count, 'reviews')}`)
    if (s.igdb_users) lines.push(`Players ${Math.round(s.igdb_users)}%${counted(s.igdb_users_count, 'ratings')}`)
    pills.push({
      key: 'igdb',
      name: 'IGDB',
      value: `${Math.round(s.igdb_critics || s.igdb_users)}%`,
      title: `IGDB: ${lines.join(' · ')}`
    })
  }
  if (s.rawg) {
    // The game's RAWG page; scores saved before its link was kept fall back to a RAWG search for the title.
    const rawgSearch = `https://rawg.io/search?query=${encodeURIComponent(game.value?.title || '')}`
    pills.push({ key: 'rawg', name: 'RAWG', logo: rawgLogo, url: s.rawg_url || rawgSearch, value: Number(s.rawg).toFixed(1), title: `RAWG players' average out of 5${counted(s.rawg_count, 'ratings')}` })
  }
  return pills.filter(Boolean)
})

const scoresFinding = ref(false)

// The page's own first lookups (of scores and of the time to beat) have finished, whatever they found.
const autoTried = reactive({ scores: false, timeToBeat: false, playModes: false })
const isGame = computed(() => !!game.value && (game.value.item_type || 'game') === 'game')

/** Scores are on their way: being looked up, or about to be (never looked up, or OpenCritic to be asked again). */
const scoresPending = computed(() =>
  isGame.value && (scoresFinding.value || (!autoTried.scores && (scores.value == null || !!scores.value.retry)))
)

/** Look up review scores. `auto`: the page's own first try, which stays quiet whatever it finds. */
async function findScores(auto = false) {
  if (!game.value || scoresFinding.value) return
  scoresFinding.value = true
  try {
    const res = await gamesApi.findScores(route.params.id)
    if (res.ok) {
      const found = res.data?.scores || {}
      game.value.scores = JSON.stringify(found)
      // The grids show the Metacritic score on the poster: keep their copy in step.
      store.updateGame({ id: game.value.id, scores: game.value.scores })
      if (!auto) {
        const any = Object.keys(found).some((k) => k !== 'retry' && k !== 'metacritic_checked')
        if (found.retry) notifyError(`${any ? 'Scores updated, but OpenCritic' : 'OpenCritic'} couldn't be reached (its daily limit may be used up). It will try again on a later visit.`)
        else if (any) notifySuccess('Scores updated.')
        else notifyError('No scores found. Metacritic has none for this title, and IGDB, RAWG or OpenCritic needs to be set up in Settings, and the title must match.')
      }
    } else if (!auto) {
      notifyError(errorMessage(res, 'Could not look up scores.'))
    }
  } catch (e) {
    console.error('Score lookup failed:', e)
    if (!auto) notifyError('Could not look up scores.')
  } finally {
    scoresFinding.value = false
    if (auto) autoTried.scores = true
  }
}

// ── Age rating ─────────────────────────────────────────────────────────────────────────────────

// The official Australian Classification marks, as on Popcornhour. "RC" (Refused Classification) has none, so it
// keeps a plain text badge.
const CLASSIFICATION_MARKS = { G: markG, PG: markPG, M: markM, 'MA15+': markMA15, 'R18+': markR18, 'X18+': markX18, CTC: markCTC }

/** The saved Australian rating ("MA15+"): null when never looked up, '' when IGDB has none. */
const ageRating = computed(() => {
  const raw = game.value?.age_rating
  return raw == null ? null : String(raw).toUpperCase().replace(/\s+/g, '')
})
const ageRatingMark = computed(() => CLASSIFICATION_MARKS[ageRating.value] || '')
const ageRatingLabel = computed(() => `Australian Classification: ${ageRating.value}`)
const ageRatingFinding = ref(false)

/** Look up the game's Australian rating. `auto`: the page's own first try, which stays quiet whatever it finds. */
async function findAgeRating(auto = false) {
  if (!game.value || ageRatingFinding.value) return
  ageRatingFinding.value = true
  try {
    const res = await gamesApi.findAgeRating(route.params.id)
    if (res.ok && !res.data?.retry) {
      const found = res.data?.age_rating || ''
      game.value.age_rating = found
      store.updateGame({ id: game.value.id, age_rating: found })
      if (!auto) {
        if (found) notifySuccess(`Rated ${found}.`)
        else notifyError('IGDB has no Australian rating for this game.')
      }
    } else if (!auto) {
      notifyError(res.ok ? 'IGDB needs to be set up in Settings to look up the age rating.' : errorMessage(res, 'Could not look up the age rating.'))
    }
  } catch (e) {
    console.error('Age rating lookup failed:', e)
    if (!auto) notifyError('Could not look up the age rating.')
  } finally {
    ageRatingFinding.value = false
  }
}

// ── How long to beat ────────────────────────────────────────────────────────────────────────────

/** The saved times in hours ({ main, extra, complete, count }): null when never looked up, {} when none found. */
const timeToBeat = computed(() => {
  const raw = game.value?.time_to_beat
  if (raw == null || raw === '') return null
  if (typeof raw === 'object') return raw
  try {
    const parsed = JSON.parse(raw)
    return parsed && typeof parsed === 'object' ? parsed : {}
  } catch {
    return {}
  }
})

/** "45 min" under an hour, else to the nearest half hour: "12 h", "12½ h". */
function formatHours(hours) {
  const h = Number(hours)
  if (!(h > 0)) return ''
  if (h < 1) return `${Math.max(Math.round(h * 60), 1)} min`
  const halves = Math.round(h * 2) / 2
  return `${Math.floor(halves)}${halves % 1 ? '½' : ''} h`
}

/** The three times, named as HowLongToBeat names them (IGDB's own names are hastily, normally and completely). */
const timeToBeatRows = computed(() => {
  const t = timeToBeat.value || {}
  return [
    { key: 'main', label: 'Main story', title: 'To the credits, without spending notable time on extras' },
    { key: 'extra', label: 'Main + extras', title: 'Mixing in some extras such as side quests' },
    { key: 'complete', label: 'Completionist', title: 'To 100% completion' }
  ]
    .filter((row) => t[row.key] > 0)
    .map((row) => ({ ...row, value: formatHours(t[row.key]) }))
})

/** The time under the title, as Popcornhour shows a film's runtime: "42h 6m". Main + extras, else the main story. */
const playtimeHours = computed(() => timeToBeat.value?.extra || timeToBeat.value?.main || 0)

const playtimeLabel = computed(() => {
  const minutes = Math.round(Number(playtimeHours.value) * 60)
  if (!(minutes > 0)) return ''
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  return h ? `${h}h${m ? ` ${m}m` : ''}` : `${m}m`
})

/** Where the times came from: IGDB's players, or HowLongToBeat's when IGDB had none ("source": "hltb"). */
const timeToBeatFromHltb = computed(() => timeToBeat.value?.source === 'hltb')
const timeToBeatSourceName = computed(() => (timeToBeatFromHltb.value ? 'HowLongToBeat' : 'IGDB'))

const playtimeTitle = computed(() =>
  `How long to beat: ${timeToBeat.value?.extra ? 'main story + extras' : 'main story'}, from ${timeToBeatSourceName.value} players' times`
)

const timeToBeatSource = computed(() => {
  const count = timeToBeat.value?.count
  const name = timeToBeatSourceName.value
  return count ? `Average of ${Number(count).toLocaleString()} ${name} players' times` : `From ${name} players' times`
})

const hltbUrl = computed(() =>
  timeToBeat.value?.hltb_id
    ? `https://howlongtobeat.com/game/${encodeURIComponent(timeToBeat.value.hltb_id)}`
    : `https://howlongtobeat.com/?q=${encodeURIComponent(game.value?.title || '')}`
)

const timeToBeatFinding = ref(false)

/** The times are on their way: being looked up, or about to be (never looked up). */
const timeToBeatPending = computed(() =>
  isGame.value && (timeToBeatFinding.value || (!autoTried.timeToBeat && timeToBeat.value == null))
)

/** Look up how long the game takes to beat. `auto`: the page's own first try, which stays quiet whatever it finds. */
async function findTimeToBeat(auto = false) {
  if (!game.value || timeToBeatFinding.value) return
  timeToBeatFinding.value = true
  try {
    const res = await gamesApi.findTimeToBeat(route.params.id)
    if (res.ok && res.data?.retry) {
      // IGDB couldn't be asked (not set up, an error or its rate limit): nothing saved, so a later visit asks again.
      if (!auto) notifyError("IGDB couldn't be reached (it may be busy, or not set up in Settings). Try again later.")
    } else if (res.ok) {
      const found = res.data?.time_to_beat || {}
      game.value.time_to_beat = JSON.stringify(found)
      store.updateGame({ id: game.value.id, time_to_beat: game.value.time_to_beat })
      if (!auto) {
        if (Object.keys(found).length) notifySuccess('Time to beat updated.')
        else notifyError("No times found on IGDB or HowLongToBeat. The title must match the game's name there.")
      }
    } else if (!auto) {
      notifyError(errorMessage(res, 'Could not look up the time to beat.'))
    }
  } catch (e) {
    console.error('Time to beat lookup failed:', e)
    if (!auto) notifyError('Could not look up the time to beat.')
  } finally {
    timeToBeatFinding.value = false
    if (auto) autoTried.timeToBeat = true
  }
}

// ── How it plays ────────────────────────────────────────────────────────────────────────────────

/** The saved play modes (utils/playModes.js): null when never looked up, {} when nothing is known. */
const playModes = computed(() => parsePlayModes(game.value?.play_modes))
const playChips = computed(() => playModeChips(playModes.value, genres.value))
const playModesSource = computed(() => {
  const m = playModes.value || {}
  if (m.edited) return 'Set by you'
  return m.platform ? `From IGDB, for ${m.platform}` : 'From IGDB'
})
const playModesFinding = ref(false)

/** On their way: being looked up, or about to be (never looked up). */
const playModesPending = computed(() =>
  isGame.value && (playModesFinding.value || (!autoTried.playModes && playModes.value == null))
)

/** Look up how the game plays. `auto`: the page's own first try, which stays quiet whatever it finds. */
async function findPlayModes(auto = false) {
  if (!game.value || playModesFinding.value) return
  if (!auto && playModes.value?.edited && !confirm("Replace the play modes you set with IGDB's?")) return
  playModesFinding.value = true
  try {
    const res = await gamesApi.findPlayModes(route.params.id)
    if (res.ok && !res.data?.retry) {
      const found = res.data?.play_modes || {}
      game.value.play_modes = JSON.stringify(found)
      // The collection's play filters read the list's copy: keep it in step.
      store.updateGame({ id: game.value.id, play_modes: game.value.play_modes })
      if (!auto) {
        if (Object.keys(found).some((k) => k !== 'igdb_id')) notifySuccess('How it plays updated.')
        else notifyError('IGDB has nothing on how this game plays. You can set it on the edit page.')
      }
    } else if (!auto) {
      notifyError(res.ok ? 'IGDB needs to be set up in Settings to look up how it plays.' : errorMessage(res, 'Could not look up how it plays.'))
    }
  } catch (e) {
    console.error('Play modes lookup failed:', e)
    if (!auto) notifyError('Could not look up how it plays.')
  } finally {
    playModesFinding.value = false
    if (auto) autoTried.playModes = true
  }
}

// ── Walkthrough (IGN's guide) ───────────────────────────────────────────────────────────────────

/** The saved walkthrough ({ title, url, chapters }): null when never looked up, {} when IGN has none. */
const walkthrough = computed(() => {
  const raw = game.value?.walkthrough
  if (raw == null || raw === '') return null
  if (typeof raw === 'object') return raw
  try {
    const parsed = JSON.parse(raw)
    return parsed && typeof parsed === 'object' ? parsed : {}
  } catch {
    return {}
  }
})

/** The chapters in the guide's order, numbered from 1, each with its parts ([] when it has none). */
const walkthroughChapters = computed(() =>
  (Array.isArray(walkthrough.value?.chapters) ? walkthrough.value.chapters : [])
    .filter((c) => c && c.title && c.url)
    .map((c, i) => ({ ...c, number: i + 1, parts: Array.isArray(c.parts) ? c.parts.filter((p) => p && p.title && p.url) : [] }))
)

/** True when IGN's chapter names carry their own numbers ("Chapter 1 - …"), so the list doesn't add its own. */
const walkthroughSelfNumbered = computed(() =>
  walkthroughChapters.value.length > 0 &&
  walkthroughChapters.value.filter((c) => /^(?:chapter|part|act|episode|mission|stage)\s+\w+|^\d/i.test(c.title)).length >=
    walkthroughChapters.value.length / 2
)

/** How many chapters show before "Show all". */
const WALKTHROUGH_PREVIEW = 8
const walkthroughExpanded = ref(false)
const visibleChapters = computed(() =>
  walkthroughExpanded.value ? walkthroughChapters.value : walkthroughChapters.value.slice(0, WALKTHROUGH_PREVIEW)
)
/** Chapters whose parts are showing, by the chapter's address. */
const openChapters = reactive({})

const walkthroughFinding = ref(false)

/** Look up the walkthrough on IGN. `auto`: the page's own first try, which stays quiet whatever it finds. */
async function findWalkthrough(auto = false) {
  if (!game.value || walkthroughFinding.value) return
  walkthroughFinding.value = true
  try {
    const res = await gamesApi.findWalkthrough(route.params.id)
    if (res.ok && res.data?.retry) {
      if (!auto) notifyError("IGN couldn't be reached. Try again later.")
    } else if (res.ok) {
      const found = res.data?.walkthrough || {}
      game.value.walkthrough = JSON.stringify(found)
      if (!auto) {
        if (found.chapters?.length) notifySuccess('Walkthrough updated.')
        // Nothing under its own title: offer the guides IGN has under other names, to pick from.
        else openWalkthroughPicker()
      }
    } else if (!auto) {
      notifyError(errorMessage(res, 'Could not look up the walkthrough.'))
    }
  } catch (e) {
    console.error('Walkthrough lookup failed:', e)
    if (!auto) notifyError('Could not look up the walkthrough.')
  } finally {
    walkthroughFinding.value = false
  }
}

/** The saved guide's IGN slug ("elden-ring"), to mark it in the picker. */
const walkthroughSlug = computed(() => (String(walkthrough.value?.url || '').match(/ign\.com\/wikis\/([a-z0-9-]+)/i) || [])[1] || '')

/** The walkthrough picker: IGN guides found under the game's other names, or under a name typed in it. */
const wtPicker = reactive({ open: false, loading: false, options: [], query: '', searched: '', error: '', applying: '' })
let wtPickerAsk = 0

function openWalkthroughPicker() {
  Object.assign(wtPicker, { open: true, options: [], query: '', searched: '', error: '', applying: '' })
  searchWalkthroughOptions('')
}

function closeWalkthroughPicker() {
  wtPickerAsk++
  wtPicker.open = false
}

/** Look for guides: from the game's own names when `query` is empty, else from that name or IGN link. */
async function searchWalkthroughOptions(query) {
  const ask = ++wtPickerAsk
  Object.assign(wtPicker, { loading: true, error: '', options: [], searched: query || '' })
  try {
    const res = await gamesApi.walkthroughOptions(route.params.id, query || '')
    if (ask !== wtPickerAsk) return
    if (!res.ok) wtPicker.error = errorMessage(res, 'Could not look on IGN.')
    else if (res.data?.retry) wtPicker.error = "IGN couldn't be reached. Try again later."
    else wtPicker.options = Array.isArray(res.data?.options) ? res.data.options : []
  } catch (e) {
    console.error('Walkthrough options failed:', e)
    if (ask === wtPickerAsk) wtPicker.error = 'Could not look on IGN.'
  } finally {
    if (ask === wtPickerAsk) wtPicker.loading = false
  }
}

/** Save the chosen guide's walkthrough; later refreshes use that guide too. */
async function chooseWalkthrough(option) {
  if (!option?.slug || wtPicker.applying) return
  wtPicker.applying = option.slug
  try {
    const res = await gamesApi.findWalkthrough(route.params.id, option.slug)
    if (res.ok && res.data?.walkthrough?.chapters?.length) {
      game.value.walkthrough = JSON.stringify(res.data.walkthrough)
      walkthroughExpanded.value = false
      closeWalkthroughPicker()
      notifySuccess('Walkthrough updated.')
    } else if (res.ok && res.data?.retry) {
      notifyError("IGN couldn't be reached. Try again later.")
    } else {
      notifyError(res.ok ? 'That guide has no walkthrough.' : errorMessage(res, 'Could not save the walkthrough.'))
    }
  } catch (e) {
    console.error('Choosing walkthrough failed:', e)
    notifyError('Could not save the walkthrough.')
  } finally {
    wtPicker.applying = ''
  }
}

// ── Background artwork ──────────────────────────────────────────────────────────────────────────

const backdropFailed = ref(false)
const backdropFinding = ref(false)
const backdropSrc = computed(() => (!backdropFailed.value && game.value?.backdrop_url) || null)
/** No artwork yet, but some is being (or is about to be) looked up: the hero keeps the artwork's size meanwhile, so
 *  the page doesn't jump down when it arrives. (null = never tried; onMounted then looks it up.) */
const backdropPending = computed(
  () =>
    !backdropSrc.value &&
    (backdropFinding.value || (game.value?.backdrop_url == null && (game.value?.item_type || 'game') === 'game'))
)

/** Look up artwork for the hero. `auto`: the page's own first try, which stays quiet when nothing is found. */
async function findBackdrop(auto = false) {
  if (!game.value || backdropFinding.value) return
  backdropFinding.value = true
  try {
    const res = await gamesApi.findBackdrop(route.params.id)
    const url = res.ok ? res.data?.backdrop_url || '' : ''
    if (res.ok || res.status === 404) {
      // The server has recorded the result (an empty string when nothing was found); mirror it.
      game.value.backdrop_url = url
      backdropFailed.value = false
      store.updateGame({ id: game.value.id, backdrop_url: url })
    }
    if (!auto) {
      if (url) notifySuccess('Background artwork added.')
      else notifyError(res.status === 404 ? 'No artwork found. IGDB or RAWG needs to be set up in Settings.' : errorMessage(res, 'Could not look up artwork.'))
    }
  } catch (e) {
    console.error('Backdrop lookup failed:', e)
    if (!auto) notifyError('Could not look up artwork.')
  } finally {
    backdropFinding.value = false
  }
}

async function removeBackdrop() {
  if (await updateItem({ backdrop_url: '' }, 'Failed to remove artwork.')) notifySuccess('Background artwork removed.')
}

async function useAsBackdrop(url) {
  if (await updateItem({ backdrop_url: url }, 'Failed to set artwork.')) {
    backdropFailed.value = false
    notifySuccess('Photo set as background.')
  }
}

const filteredCoverGalleryItems = computed(() => {
  const query = normalizeSearch(coverGalleryFilter.value)
  if (!query) return coverGalleryItems.value
  return coverGalleryItems.value.filter(
    (item) => normalizeSearch(item.name).includes(query) || normalizeSearch(item.filename).includes(query)
  )
})

const currentCoverSrc = computed(() => {
  if (!game.value) return null
  if (game.value.cover_url && !coverHasError.value) return game.value.cover_url
  if (needsAutoCover(game.value.item_type)) return makeFallbackCoverDataUrl(game.value)
  return null
})

const coverBusy = computed(
  () =>
    coverUploading.value || enriching.value || placeholderApplying.value || coverGalleryApplying.value || backdropFinding.value
)
const coverBusyLabel = computed(() => {
  if (coverUploading.value) return 'Uploading…'
  if (backdropFinding.value) return 'Finding artwork…'
  if (enriching.value) return 'Fetching cover…'
  if (placeholderApplying.value) return 'Applying…'
  return ''
})

const searchText = computed(() => `${game.value?.title || ''} ${game.value?.platform_name || ''}`.trim())
const ebayUrl = computed(
  () => `https://www.ebay.com.au/sch/i.html?_nkw=${encodeURIComponent(searchText.value)}&LH_Sold=1&LH_Complete=1`
)
const priceChartingUrl = computed(
  () => `https://www.pricecharting.com/search-products?type=prices&q=${encodeURIComponent(searchText.value)}`
)

// ── Menus & dialogs ─────────────────────────────────────────────────────────────────────────────

function closeMenus(except = null) {
  rootEl.value?.querySelectorAll('details.menu[open]').forEach((el) => {
    if (el !== except) el.open = false
  })
}

/** A menu opens downward, or upward when there isn't room for it below its button but there is more above (the
 *  ⋮ menu sits low on a phone). Either way it's kept on screen, scrolling inside itself if it's still too tall. */
function onMenuToggle(event) {
  const menu = event.target
  if (!(menu instanceof HTMLDetailsElement) || !menu.classList.contains('menu') || !menu.open) return
  const list = menu.querySelector(':scope > .menu-list')
  const trigger = menu.querySelector(':scope > summary')
  if (!list || !trigger) return
  menu.classList.remove('menu-up')
  list.style.maxHeight = ''
  const gap = 12
  const screen = window.visualViewport?.height || window.innerHeight
  const box = trigger.getBoundingClientRect()
  const below = screen - box.bottom - gap
  const above = box.top - gap
  const up = list.scrollHeight > below && above > below
  menu.classList.toggle('menu-up', up)
  list.style.maxHeight = `${Math.max(160, Math.floor(up ? above : below))}px`
}

function onDocumentPointerDown(event) {
  closeMenus(event.target?.closest?.('details.menu') || null)
}

function onDocumentKeydown(event) {
  if (openShotView.value && (event.key === 'ArrowRight' || event.key === 'ArrowLeft')) {
    stepShot(event.key === 'ArrowRight' ? 1 : -1)
    return
  }
  if (event.key !== 'Escape') return
  if (trailerOpen.value) closeTrailer()
  else if (openShotView.value) closeShot()
  else if (lightboxImage.value) lightboxImage.value = null
  else if (wtPicker.open) closeWalkthroughPicker()
  else if (coverGalleryOpen.value) closeCoverGallery()
  else if (valueEditing.value) valueEditing.value = false
  else closeMenus()
}

// ── Back and trailer ────────────────────────────────────────────────────────────────────────────

/** True when this page was reached from another page of the app, so Back can return there. */
const canGoBack = () => !!window.history.state?.back

/** Back to where you came from; opened straight from a link (nothing to go back to), to the collection. */
function goBack() {
  if (canGoBack()) router.back()
  else router.push('/library')
}

const trailerKey = computed(() => String(game.value?.trailer_key || '').trim() || null)
/** The player is open while the address has ?trailer=1: opening it adds a history entry, so the phone's Back closes
 *  the player instead of leaving the page. */
const trailerOpen = computed(() => route.query.trailer === '1')

function openTrailer() {
  router.push({ query: { ...route.query, trailer: '1' } })
}

function closeTrailer() {
  // Back undoes the entry opening it added; a page opened with ?trailer=1 already has nothing to go back to.
  if (canGoBack()) router.back()
  else {
    const { trailer, ...query } = route.query
    router.replace({ query })
  }
}

const trailerFinding = ref(false)

/** Look up the trailer on IGDB. `auto`: the page's own first try, which stays quiet when nothing is found. */
async function findTrailer(auto = false) {
  if (!game.value || trailerFinding.value) return
  trailerFinding.value = true
  try {
    const res = await gamesApi.findTrailer(route.params.id)
    if (res.ok || res.status === 404) {
      // The server has recorded the result (an empty string when nothing was found); mirror it.
      game.value.trailer_key = res.ok ? res.data?.trailer_key || '' : ''
    }
    if (!auto) {
      if (res.ok && res.data?.trailer_key) notifySuccess('Trailer found.')
      else notifyError(res.status === 404 ? 'No trailer found. IGDB needs to be set up in Settings, and the title must match.' : errorMessage(res, 'Could not look up a trailer.'))
    }
  } catch (e) {
    console.error('Trailer lookup failed:', e)
    if (!auto) notifyError('Could not look up a trailer.')
  } finally {
    trailerFinding.value = false
  }
}

// ── Screenshots and similar games (from IGDB, at the bottom) ─────────────────────────────────────

/** Not saved with the item: asked for on each visit (the server keeps IGDB's answer for an hour). */
const extras = ref({ screenshots: [], similar: [] })

async function loadExtras() {
  try {
    // The game's IGDB page, as a game not in the collection gets it (IgdbGame.vue), when the item is matched to one;
    // else the server finds the game by the item's title.
    const igdbId = igdbIdOf(game.value)
    if (igdbId) {
      const res = await igdbGamesApi.get(igdbId)
      const page = res.ok ? res.data?.game : null
      if (page) extras.value = { screenshots: page.screenshots || [], similar: page.similar || [] }
      return
    }
    const res = await gamesApi.extras(route.params.id)
    if (res.ok) extras.value = { screenshots: res.data?.screenshots || [], similar: res.data?.similar || [] }
  } catch (e) {
    console.error('Screenshots and similar games lookup failed:', e)
  }
}

/** Similar games, each with your item for it (collection or wishlist), or null. */
const similarGames = computed(() => {
  const owned = ownedFinder(store.games)
  return extras.value.similar.map((g) => ({ ...g, owned: owned(g) }))
})

/** The screenshot shown large while the address has ?shot=N: { index, shot }, or null. */
const openShotView = computed(() => {
  const index = Number(route.query.shot)
  if (route.query.shot == null || !Number.isInteger(index)) return null
  const shot = extras.value.screenshots[index]
  return shot ? { index, shot } : null
})

/** Opening adds a history entry, so the phone's Back closes it. */
function openShot(index) {
  router.push({ query: { ...route.query, shot: String(index) } })
}

function closeShot() {
  if (canGoBack()) router.back()
  else {
    const { shot, ...query } = route.query
    router.replace({ query })
  }
}

/** The next or previous screenshot, in place (not another Back step each). */
function stepShot(step) {
  const n = extras.value.screenshots.length
  if (!openShotView.value || n < 2) return
  router.replace({ query: { ...route.query, shot: String((openShotView.value.index + step + n) % n) } })
}

// The page behind an open photo, gallery, trailer or screenshot doesn't scroll.
watch(
  () => coverGalleryOpen.value || wtPicker.open || !!lightboxImage.value || (trailerOpen.value && !!trailerKey.value) || !!openShotView.value,
  (open) => {
    document.body.style.overflow = open ? 'hidden' : ''
  }
)

// ── Chart ───────────────────────────────────────────────────────────────────────────────────────

function destroyChart() {
  if (chartInstance) {
    chartInstance.destroy()
    chartInstance = null
  }
}

function buildChart() {
  destroyChart()
  if (!priceChartEl.value) return

  const css = getComputedStyle(document.documentElement)
  const muted = css.getPropertyValue('--text-muted').trim() || '#94a3b8'
  const grid = 'rgba(255, 255, 255, 0.06)'
  const relevant = relevantKey()

  // priceHistory is ordered newest-first; reverse for chronological order on chart
  const ordered = [...priceHistory.value].reverse()
  const labels = ordered.map((r) => formatChartDate(r.fetched_at))
  const colors = { loose: '#60a5fa', complete: '#34d399', new: '#fb923c' }
  const datasets = PRICE_KEYS.map(({ key, field, label }) => ({
    label,
    data: ordered.map((r) => num(r[field])),
    borderColor: colors[key],
    backgroundColor: colors[key],
    borderWidth: key === relevant ? 3 : 1.5,
    tension: 0.3,
    pointRadius: key === relevant ? 3.5 : 2.5,
    pointHoverRadius: 5,
    spanGaps: true
  })).filter((ds) => ds.data.some((v) => v != null))

  if (purchasePrice.value != null && !isWishlist.value) {
    datasets.push({
      label: 'Paid',
      data: labels.map(() => purchasePrice.value),
      borderColor: '#facc15',
      backgroundColor: '#facc15',
      borderDash: [6, 4],
      borderWidth: 1.5,
      tension: 0,
      pointRadius: 0,
      pointHoverRadius: 0
    })
  }

  chartInstance = new Chart(priceChartEl.value, {
    type: 'line',
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      plugins: {
        legend: {
          position: 'top',
          align: 'end',
          labels: { color: muted, boxWidth: 10, boxHeight: 10, usePointStyle: true, pointStyle: 'circle', font: { size: 11 } }
        },
        tooltip: {
          callbacks: {
            label: (item) => `${item.dataset.label}: ${price(item.parsed.y)}`,
            footer(items) {
              const idx = items[0]?.dataIndex
              const src = idx == null ? '' : ordered[idx]?.source
              return src ? [sourceLabel(src)] : []
            }
          }
        }
      },
      scales: {
        x: { ticks: { color: muted, font: { size: 11 }, maxRotation: 0, autoSkip: true }, grid: { color: grid } },
        y: {
          beginAtZero: false,
          ticks: { color: muted, font: { size: 11 }, callback: (v) => money(v, { whole: true }) },
          grid: { color: grid }
        }
      }
    }
  })
}

watch([priceHistory, purchasePrice, () => game.value?.completeness], async () => {
  if (!hasChart.value) {
    destroyChart()
    return
  }
  await nextTick()
  buildChart()
})

// ── Saving ──────────────────────────────────────────────────────────────────────────────────────

/** Save fields of this item, and keep the collection's copy in step so Back shows the change. */
async function updateItem(patch, failMessage) {
  // Only the changed fields: the server keeps the rest. (The whole item would send back fields as the server gives
  // them, such as play_modes as text, which it doesn't take.)
  const res = await gamesApi.update(route.params.id, patch)
  if (!res.ok) {
    if (res.status !== 404) notifyError(errorMessage(res, failMessage))
    return false
  }
  Object.assign(game.value, patch)
  store.updateGame({ id: game.value.id, ...patch })
  return true
}

// ── Wishlist and Status ────────────────────────────────────────────────────────────────────────

const trackSaving = ref(false)

/** Delete this item and leave its page: for a game found on IGDB, for that game's own page (with Add to collection
 *  and Add to wishlist, so it can go straight back), else for the list it was in. */
async function removeItem(done, failMessage) {
  if (trackSaving.value || !game.value) return
  trackSaving.value = true
  try {
    const res = await gamesApi.remove(route.params.id)
    if (!res.ok) {
      notifyError(errorMessage(res, failMessage))
      return
    }
    const item = game.value
    const igdbId = (item.item_type || 'game') === 'game' ? igdbIdOf(item) : null
    store.removeGame(item.id)
    notifySuccess(done)
    // Replace: Back mustn't return to the deleted item's page.
    router.replace(igdbId ? `/igdb/${igdbId}` : item.is_wishlist ? '/wishlist' : '/library')
  } catch (e) {
    console.error('Failed to remove:', e)
    notifyError(failMessage)
  } finally {
    trackSaving.value = false
  }
}

/** Off the wishlist. Asks first only when there's something of yours on it (notes, a price to wait for). */
async function removeFromWishlist() {
  const item = game.value
  if ((item?.notes || item?.wishlist_max_price) && !confirm(`Take “${item.title}” off your wishlist? Its notes and price are deleted too.`)) return
  await removeItem('Removed from your wishlist.', 'Failed to update the wishlist.')
}

/** Out of the collection: your copy's details go with it, so it asks first. */
async function removeFromCollection() {
  if (!confirm(`Remove “${game.value.title}” from your collection? What you paid, its condition and notes are deleted. This can't be undone.`)) return
  await removeItem('Removed from your collection.', 'Failed to remove it from your collection.')
}

/** Playing, Completed, Paused or Dropped; '' clears it (back to the Backlog). */
async function setPlayStatus(value) {
  if (trackSaving.value || value === playStatusOf(game.value)) return
  trackSaving.value = true
  // The server clears the status for ''; the page keeps null, as a fresh item has.
  const ok = await updateItem({ play_status: value }, 'Failed to update the status.')
  if (ok && !value) {
    game.value.play_status = null
    store.updateGame({ id: game.value.id, play_status: null })
  }
  // A status takes the game out of Play next (the server does the same).
  if (ok && value) {
    game.value.play_next = null
    store.updateGame({ id: game.value.id, play_next: null })
  }
  trackSaving.value = false
}

/** Into Play next (at the end of the queue, its status cleared so it's in the Backlog), or out of it. */
async function setPlayNext(on) {
  if (trackSaving.value || !game.value) return
  trackSaving.value = true
  try {
    const res = await gamesApi.update(route.params.id, { play_next: on })
    if (!res.ok) {
      notifyError(errorMessage(res, 'Failed to update Play next.'))
      return
    }
    // The server picks the place; read it back so the queue page has it.
    const fresh = on ? await gamesApi.get(route.params.id) : null
    const patch = { play_next: on ? fresh?.data?.play_next ?? Number.MAX_SAFE_INTEGER : null, play_status: on ? null : game.value.play_status }
    Object.assign(game.value, patch)
    store.updateGame({ id: game.value.id, ...patch })
    if (on) notifySuccess('Added to Play next.')
  } catch (e) {
    console.error('Failed to update Play next:', e)
    notifyError('Failed to update Play next.')
  } finally {
    trackSaving.value = false
  }
}

function startValueEdit() {
  valueDraft.value = currentValue.value != null ? currentValue.value.toFixed(2) : ''
  valueEditing.value = true
  nextTick(() => {
    valueInput.value?.focus()
    valueInput.value?.select()
  })
}

async function saveValueEdit() {
  const parsed = num(valueDraft.value)
  if (parsed == null || parsed < 0) {
    notifyError('Please enter a valid amount.')
    return
  }
  valueSaving.value = true
  try {
    if (await updateItem({ current_value: parsed }, 'Failed to update value.')) {
      valueEditing.value = false
      notifySuccess('Value updated.')
    }
  } catch (e) {
    console.error('Failed updating value:', e)
    notifyError('Failed to update value.')
  } finally {
    valueSaving.value = false
  }
}

// ── Prices ──────────────────────────────────────────────────────────────────────────────────────

function openPriceBrowserSearch() {
  if (!game.value) return
  const query = {}
  const title = String(game.value.title || '').trim()
  const platform = String(game.value.platform_name || '').trim().toLowerCase()
  if (title) query.search = title
  if (platform) query.platform = platform
  if (game.value.id != null) query.linkGame = String(game.value.id)
  query.returnTo = `/game/${game.value.id}`
  router.push({ path: '/prices', query })
}

function entryDisplayValue(entry) {
  const parts = PRICE_KEYS.filter(({ field }) => num(entry?.[field]) != null).map(
    ({ field, label }) => `${label} ${price(entry[field])}`
  )
  return parts.length ? parts.join(' · ') : '—'
}

async function checkPrice(source) {
  if (priceLoading.value) return
  const fallback = source === 'ebay' ? 'eBay price check failed.' : 'Price check failed.'
  priceLoading.value = source
  priceError.value = ''
  marketSuggestion.value = null
  rawgReference.value = null
  try {
    const res = await priceApi.check(route.params.id, source === 'ebay' ? 'ebay' : null)
    const data = res.data || {}
    if (!res.ok) {
      priceError.value = errorMessage(res, fallback)
      notifyError(priceError.value)
      return
    }
    if (data.error) {
      priceError.value = data.error
      if (data.source === 'rawg') rawgReference.value = data
    } else {
      marketSuggestion.value = data
      await loadPriceHistory()
    }
  } catch (e) {
    console.error(e)
    priceError.value = fallback
    notifyError(fallback)
  } finally {
    priceLoading.value = null
  }
}

async function setMarketSuggestionAsCurrentValue() {
  const marketPrice = num(marketSuggestion.value?.market_price)
  if (marketPrice == null || !game.value) return
  settingSuggestedValue.value = true
  try {
    if (await updateItem({ current_value: marketPrice }, 'Failed to set current value.')) {
      marketSuggestion.value = null
      notifySuccess('Current value updated.')
    }
  } catch (e) {
    console.error('Failed setting current value:', e)
    notifyError('Failed to set current value.')
  } finally {
    settingSuggestedValue.value = false
  }
}

async function loadPriceHistory() {
  try {
    const res = await priceApi.history(route.params.id)
    if (res.ok) priceHistory.value = Array.isArray(res.data) ? res.data : []
  } catch (e) {
    console.error('Failed to load price history:', e)
    notifyError('Failed to load price history.')
  }
}

const manualEntryValid = computed(() => {
  const values = PRICE_KEYS.map(({ field }) => num(manualEntry.value[field]))
  return values.some((v) => v != null) && values.every((v) => v == null || v >= 0)
})

async function addManualEntry() {
  if (!manualEntryValid.value) return
  const payload = Object.fromEntries(PRICE_KEYS.map(({ field }) => [field, num(manualEntry.value[field])]))
  manualSaving.value = true
  try {
    const res = await priceApi.manual(route.params.id, payload)
    if (res.ok) {
      manualEntry.value = { loose_price: '', complete_price: '', new_price: '' }
      notifySuccess('Price added.')
      await loadPriceHistory()
    } else {
      notifyError(errorMessage(res, 'Failed to save manual entry.'))
    }
  } catch (e) {
    console.error('Failed to save manual entry:', e)
    notifyError('Failed to save manual entry.')
  } finally {
    manualSaving.value = false
  }
}

async function removePriceEntry(entry) {
  if (!entry?.id) return
  if (!confirm(`Delete the ${sourceLabel(entry.source)} price from ${formatDate(entry.fetched_at)}?`)) return

  deletingEntryId.value = entry.id
  try {
    const res = await priceApi.deleteHistory(route.params.id, entry.id)
    if (!res.ok) {
      notifyError(errorMessage(res, 'Failed to delete price entry.'))
      return
    }
    notifySuccess('Price entry removed.')
    await loadPriceHistory()
  } catch (e) {
    console.error('Failed to delete price entry:', e)
    notifyError('Failed to delete price entry.')
  } finally {
    deletingEntryId.value = null
  }
}

// ── Cover ───────────────────────────────────────────────────────────────────────────────────────

async function saveCoverUrl(url) {
  const saved = await updateItem({ cover_url: url }, 'Failed to save cover.')
  if (saved) coverHasError.value = false
  return saved
}

async function enrichCover() {
  enriching.value = true
  try {
    const res = await gamesApi.enrich(route.params.id)
    if (res.ok) {
      notifySuccess('Cover enriched.')
      await loadGame()
      store.updateGame({ id: game.value.id, cover_url: game.value.cover_url })
    } else {
      notifyError(errorMessage(res, 'Could not enrich cover.'))
    }
  } catch (e) {
    console.error('Enrich failed:', e)
    notifyError('Cover enrichment failed.')
  } finally {
    enriching.value = false
  }
}

async function useConsolePlaceholder() {
  if (!game.value) return
  placeholderApplying.value = true
  try {
    const res = await gamesApi.placeholderCover(route.params.id)
    if (!res.ok) {
      notifyError(errorMessage(res, 'Could not apply console placeholder.'))
      return
    }
    const newUrl = res.data?.cover_url
    if (newUrl) {
      game.value.cover_url = newUrl
      coverHasError.value = false
      store.updateGame({ id: game.value.id, cover_url: newUrl })
    }
    notifySuccess('Console placeholder applied.')
  } catch (e) {
    console.error('Placeholder apply failed:', e)
    notifyError('Could not apply console placeholder.')
  } finally {
    placeholderApplying.value = false
  }
}

async function removeCover() {
  if (!confirm('Remove this cover?')) return
  if (await saveCoverUrl('')) notifySuccess('Cover removed.')
}

function hasMissingOrFallbackCover() {
  const url = game.value?.cover_url
  return !url || isSvgDataCover(url)
}

async function tryAutoEnrichNonGameCover() {
  if (!game.value || !needsAutoCover(game.value.item_type)) return false
  if (coverAutoEnrichTried.value) return false
  coverAutoEnrichTried.value = true

  try {
    const res = await gamesApi.enrich(route.params.id)
    const enriched = res.ok ? res.data?.cover_url || null : null
    if (enriched) {
      game.value.cover_url = enriched
      coverHasError.value = false
      return true
    }
  } catch (e) {
    console.warn('Auto enrich cover failed:', e)
  }
  return false
}

async function ensureNonGameCover() {
  if (!game.value || !needsAutoCover(game.value.item_type)) return
  if (coverAutoFixing.value) return
  if (!coverHasError.value && !hasMissingOrFallbackCover()) return

  coverAutoFixing.value = true
  try {
    if (await tryAutoEnrichNonGameCover()) return

    const fallback = makeFallbackCoverDataUrl(game.value)
    if (game.value.cover_url !== fallback) {
      await saveCoverUrl(fallback)
    } else {
      coverHasError.value = false
    }
  } finally {
    coverAutoFixing.value = false
  }
}

async function onDetailCoverError() {
  coverHasError.value = true
  await ensureNonGameCover()
}

function triggerCoverUpload() {
  if (coverBusy.value) return
  coverFileInput.value?.click()
}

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
      coverUploadError.value = errorMessage(res, 'Upload failed.')
      notifyError(coverUploadError.value)
      return
    }
    if (await saveCoverUrl(res.data.url)) notifySuccess('Cover uploaded.')
  } catch (e) {
    console.error(e)
    coverUploadError.value = 'Upload failed.'
    notifyError('Upload failed.')
  } finally {
    coverUploading.value = false
    event.target.value = ''
  }
}

async function loadCoverGallery() {
  coverGalleryLoading.value = true
  coverGalleryError.value = ''
  try {
    const res = await lookupApi.consoleFallbacks()
    if (!res.ok) {
      coverGalleryError.value = errorMessage(res, 'Could not load gallery.')
      return
    }
    coverGalleryItems.value = Array.isArray(res.data?.items) ? res.data.items : []
  } catch (e) {
    console.error('Failed loading console gallery:', e)
    coverGalleryError.value = 'Could not load gallery.'
  } finally {
    coverGalleryLoading.value = false
  }
}

async function openCoverGallery() {
  coverGalleryOpen.value = true
  if (!coverGalleryItems.value.length) await loadCoverGallery()
}

function closeCoverGallery() {
  coverGalleryOpen.value = false
}

async function applyGalleryCover(url) {
  if (!url || coverGalleryApplying.value) return
  coverGalleryApplying.value = true
  try {
    if (await saveCoverUrl(url)) {
      notifySuccess('Cover set from gallery.')
      closeCoverGallery()
    }
  } finally {
    coverGalleryApplying.value = false
  }
}

// ── Photos ──────────────────────────────────────────────────────────────────────────────────────

async function loadItemImages() {
  imagesLoading.value = true
  try {
    const res = await gamesApi.getImages(route.params.id)
    if (res.ok) itemImages.value = res.data || []
  } catch (e) {
    console.error('Failed to load images:', e)
  } finally {
    imagesLoading.value = false
  }
}

/** The server picks a new cover when the primary photo changes; fetch it so the page and the collection match. */
async function syncCoverFromServer() {
  const res = await gamesApi.get(route.params.id)
  if (res.ok && game.value) {
    game.value.cover_url = res.data.cover_url
    coverHasError.value = false
    store.updateGame({ id: game.value.id, cover_url: res.data.cover_url })
  }
}

function triggerGalleryUpload() {
  if (galleryUploading.value) return
  galleryFileInput.value?.click()
}

async function onGalleryFileSelected(event) {
  const files = event.target.files
  if (!files || !files.length) return

  galleryUploading.value = true
  let okCount = 0
  let coverChanged = false
  try {
    for (const file of files) {
      if (file.size > 5 * 1024 * 1024) {
        notifyError(`${file.name} exceeds the 5 MB limit.`)
        continue
      }
      const form = new FormData()
      form.append('file', file)
      const res = await gamesApi.uploadCover(form) // same endpoint stores the file
      if (!res.ok) {
        notifyError(`Failed to upload ${file.name}.`)
        continue
      }
      const addRes = await gamesApi.uploadImage(route.params.id, { image_url: res.data.url })
      if (addRes.ok) {
        okCount++
        if (addRes.data?.is_primary) coverChanged = true
      }
    }
    if (okCount > 0) {
      notifySuccess(okCount === 1 ? 'Photo added.' : `${okCount} photos added.`)
      await loadItemImages()
      if (coverChanged) await syncCoverFromServer()
    }
  } catch (e) {
    console.error('Gallery upload error:', e)
    notifyError('Photo upload failed.')
  } finally {
    galleryUploading.value = false
    event.target.value = ''
  }
}

async function deleteItemImage(imgId) {
  if (!confirm('Delete this photo?')) return
  try {
    const res = await gamesApi.deleteImage(route.params.id, imgId)
    if (!res.ok) {
      notifyError(errorMessage(res, 'Failed to delete photo.'))
      return
    }
    notifySuccess('Photo deleted.')
    await loadItemImages()
    await syncCoverFromServer()
  } catch (e) {
    console.error('Error deleting image:', e)
    notifyError('Failed to delete photo.')
  }
}

async function setPrimaryItemImage(imgId) {
  try {
    const res = await gamesApi.setPrimaryImage(route.params.id, imgId)
    if (!res.ok) {
      notifyError(errorMessage(res, 'Failed to set cover.'))
      return
    }
    notifySuccess('Cover updated.')
    await loadItemImages()
    await syncCoverFromServer()
  } catch (e) {
    console.error('Error setting cover:', e)
    notifyError('Failed to set cover.')
  }
}

// ── Item ────────────────────────────────────────────────────────────────────────────────────────

async function loadGame() {
  try {
    const res = await gamesApi.get(route.params.id)
    if (res.ok) {
      game.value = res.data
      coverAutoEnrichTried.value = false
      coverHasError.value = false
      await ensureNonGameCover()
    } else if (res.status === 404) {
      game.value = null
    }
  } catch (e) {
    console.error('Failed to load game:', e)
    notifyError('Failed to load item.')
  } finally {
    loading.value = false
  }
}

async function deleteGame() {
  if (!game.value) return
  if (!confirm(`Delete “${game.value.title}”? This can't be undone.`)) return

  try {
    const res = await gamesApi.remove(route.params.id)
    if (!res.ok) {
      notifyError(errorMessage(res, 'Failed to delete item.'))
      return
    }
    const wasWishlist = isWishlist.value
    store.removeGame(game.value.id)
    notifySuccess('Item deleted.')
    router.push(wasWishlist ? '/wishlist' : '/library')
  } catch (e) {
    console.error('Failed to delete:', e)
    notifyError('Failed to delete item.')
  }
}

onMounted(async () => {
  document.addEventListener('pointerdown', onDocumentPointerDown)
  // toggle doesn't bubble, so it's caught on the way down.
  document.addEventListener('toggle', onMenuToggle, true)
  document.addEventListener('keydown', onDocumentKeydown)
  window.addEventListener('resize', measureDescription)
  await loadGame()
  nextTick(measureDescription)
  if (!game.value) return
  // Games get artwork looked up once (null = never tried); other items keep the blurred cover.
  if (game.value.backdrop_url == null && (game.value.item_type || 'game') === 'game') findBackdrop(true)
  // Scores too: looked up once for games (null = never tried).
  // `retry`: OpenCritic couldn't be asked last time (e.g. its daily limit was used up), so try again.
  if ((scores.value == null || scores.value.retry) && (game.value.item_type || 'game') === 'game') findScores(true)
  // And the trailer (null = never tried).
  if (game.value.trailer_key == null && (game.value.item_type || 'game') === 'game') findTrailer(true)
  // And how long it takes to beat (null = never tried).
  if (timeToBeat.value == null && (game.value.item_type || 'game') === 'game') findTimeToBeat(true)
  // And the overview (null = never tried).
  if (game.value.description == null && (game.value.item_type || 'game') === 'game') findOverview()
  // And the Australian age rating (null = never tried).
  if (game.value.age_rating == null && (game.value.item_type || 'game') === 'game') findAgeRating(true)
  // And how it plays (null = never tried).
  if (playModes.value == null && (game.value.item_type || 'game') === 'game') findPlayModes(true)
  // And the walkthrough on IGN (null = never tried).
  if (walkthrough.value == null && (game.value.item_type || 'game') === 'game') findWalkthrough(true)
  // Screenshots and similar games for the bottom of the page, on every visit (they aren't saved).
  if ((game.value.item_type || 'game') === 'game') {
    store.load()
    loadExtras()
  }
  await Promise.all([loadItemImages(), loadPriceHistory()])
})

onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onDocumentPointerDown)
  document.removeEventListener('toggle', onMenuToggle, true)
  document.removeEventListener('keydown', onDocumentKeydown)
  window.removeEventListener('resize', measureDescription)
  document.body.style.overflow = ''
  destroyChart()
})
</script>

<style scoped>
/* ── Layout ─────────────────────────────────────────────────────────────────────────────────── */
.detail-page {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.detail-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 300px;
  gap: 1.5rem;
  align-items: start;
}

.detail-layout.no-side {
  grid-template-columns: minmax(0, 1fr);
}

.side-column,
.info-column {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  min-width: 0;
  grid-row: 1;
}

.info-column {
  grid-column: 1;
}

/* Photos sit on the right and stay in view while the long left column scrolls. */
.side-column {
  grid-column: 2;
  position: sticky;
  top: 1rem;
}

/* These cards are big panels, not tiles: don't lift them on hover like the collection cards. */
.card:hover {
  transform: none;
  box-shadow: var(--glass-shadow);
  border-color: var(--glass-border);
}

.section-card {
  padding: 1.25rem;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  flex-wrap: wrap;
  margin-bottom: 1rem;
}

.section-title {
  font-size: 0.8rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-muted);
  margin: 0 0 1rem;
}

.section-head .section-title {
  margin: 0;
}

.section-count {
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-muted);
  background: rgba(255, 255, 255, 0.06);
  border-radius: 999px;
  padding: 0.1rem 0.5rem;
}

.small {
  font-size: 0.82rem;
}

.text-danger {
  color: var(--error) !important;
}

.mt-half {
  margin-top: 0.5rem;
}

.btn-sm {
  min-height: 34px;
  padding: 0.35rem 0.75rem;
  font-size: 0.8rem;
  border-radius: 0.55rem;
  gap: 0.35rem;
}

.btn-compact {
  min-height: 36px;
  padding: 0.4rem 0.85rem;
  font-size: 0.82rem;
  border-radius: 0.6rem;
  text-decoration: none;
  white-space: nowrap;
}

.btn:disabled,
.menu-item:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.link-btn {
  background: none;
  border: none;
  padding: 0;
  color: var(--primary);
  font: inherit;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
}

.link-btn:hover {
  text-decoration: underline;
}

.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  flex-shrink: 0;
  border-radius: 0.5rem;
  border: 1px solid var(--glass-border);
  background: rgba(0, 0, 0, 0.55);
  backdrop-filter: blur(8px);
  color: var(--text);
  font-size: 0.8rem;
  line-height: 1;
  cursor: pointer;
  transition: background-color 0.2s, border-color 0.2s;
}

.icon-btn:hover {
  background: rgba(63, 63, 70, 0.9);
  border-color: var(--glass-border-hover);
}

.icon-btn.danger:hover {
  background: rgba(239, 68, 68, 0.85);
}

.inline-error {
  margin-top: 0.5rem;
  font-size: 0.8rem;
  color: var(--error);
}

.empty-hint {
  font-size: 0.85rem;
  color: var(--text-muted);
}

.empty-hint a,
.prose :deep(a) {
  color: var(--accent-tertiary);
}

/* ── Hero ───────────────────────────────────────────────────────────────────────────────────── */
/* Edge to edge across the content area from the very top: the artwork, fading into the page at the bottom, with
   the poster and title over its lower edge. */
.hero {
  position: relative;
  z-index: 3; /* its menus open over the cards below */
  margin: calc(-1 * var(--container-padding)) calc(-1 * var(--container-padding)) 0;
}

.hero-backdrop {
  position: relative;
  height: clamp(170px, 22vw, 280px);
  overflow: hidden;
  background:
    radial-gradient(circle at 15% 20%, color-mix(in srgb, var(--primary) 40%, transparent), transparent 55%),
    radial-gradient(circle at 85% 90%, color-mix(in srgb, var(--secondary) 30%, transparent), transparent 55%),
    #111114;
}

/* Roughly 16:9 of the content width, capped. (Not aspect-ratio + max-height: the cap would also narrow it.) */
.hero.has-art .hero-backdrop {
  height: clamp(240px, 42vw, 520px);
}

.hero-art {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center 30%;
  animation: hero-art-in 0.5s ease both;
}

@keyframes hero-art-in {
  from {
    opacity: 0;
  }
}

/* Artwork being looked up: its space held, the stand-in behind softly pulsing like the other placeholders. */
.hero.art-pending .hero-backdrop {
  animation: ghost-pulse 1.6s ease-in-out infinite;
}

/* No artwork: the cover, blurred and stretched. */
.hero-blur {
  position: absolute;
  inset: -15%;
  width: 130%;
  height: 130%;
  object-fit: cover;
  filter: blur(32px) saturate(1.4);
  opacity: 0.8;
}

/* The picture fades into the page from the bottom, clearing about three quarters of the way up. */
.hero-fade {
  position: absolute;
  inset: 0;
  background: linear-gradient(to top, var(--bg) 0%, color-mix(in srgb, var(--bg) 55%, transparent) 35%, transparent 75%);
}

.hero-content {
  position: relative;
  display: grid;
  grid-template-columns: 224px minmax(0, 1fr);
  gap: 2rem;
  padding: 0 var(--container-padding);
  margin-top: -6rem;
  align-items: start;
}

.hero.has-art .hero-content {
  margin-top: -8rem;
}

.hero-poster {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  min-width: 0;
}

.hero-poster .cover-large {
  box-shadow: 0 18px 45px rgba(0, 0, 0, 0.6);
  border: 1px solid rgba(255, 255, 255, 0.1);
}

.hero-info {
  display: flex;
  flex-direction: column;
  gap: 1rem;
  min-width: 0;
  padding-top: 3rem;
}

.hero-title {
  font-size: clamp(1.6rem, 1rem + 2.4vw, 3rem);
  font-weight: 800;
  line-height: 1.08;
  letter-spacing: -0.025em;
  overflow-wrap: anywhere;
  text-shadow: 0 2px 18px rgba(0, 0, 0, 0.6);
}

.hero-title-wrap {
  position: relative;
}

/* ── Buttons floating over the artwork (Back, Watch trailer), like Popcornhour ───────────────────── */
/* Dark see-through glass; with Liquid glass on (style.css) they turn into clear glass with a sheen. */
.float-glass {
  color: #fff;
  background: rgba(0, 0, 0, 0.45);
  border: 1px solid rgba(255, 255, 255, 0.15);
  -webkit-backdrop-filter: blur(12px);
  backdrop-filter: blur(12px);
  cursor: pointer;
  transition: transform 0.15s ease, background-color 0.15s ease;
}

.float-glass:active {
  transform: scale(0.95);
}

.float-glass svg {
  flex-shrink: 0;
}

/* Back: phones only (wider screens have the sidebar and the browser's own Back), top left, clear of the status bar. */
.float-back {
  display: none;
  position: fixed;
  top: max(0.75rem, env(safe-area-inset-top));
  left: 0.75rem;
  z-index: 90;
  width: 2.5rem;
  height: 2.5rem;
  border-radius: 999px;
  align-items: center;
  justify-content: center;
}

.float-back svg {
  width: 1.25rem;
  height: 1.25rem;
}

.trailer-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.625rem 1.25rem;
  border-radius: 999px;
  font-size: 0.875rem;
  font-weight: 600;
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.35);
}

.trailer-btn svg {
  width: 1rem;
  height: 1rem;
}

@media (hover: hover) {
  .trailer-btn:hover {
    background-color: rgba(0, 0, 0, 0.65);
  }
}

/* The top right corner of the picture: Watch trailer (larger screens), Edit and more actions. */
.hero-corner {
  position: absolute;
  top: 1rem;
  right: var(--container-padding);
  z-index: 4;
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

/* Edit and more actions: round glass buttons, the size of Back. */
.float-round {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.5rem;
  height: 2.5rem;
  padding: 0;
  border-radius: 999px;
  box-shadow: 0 10px 25px rgba(0, 0, 0, 0.35);
}

.float-round svg {
  width: 1.15rem;
  height: 1.15rem;
}

.float-round[aria-expanded='true'] {
  background-color: rgba(255, 255, 255, 0.2);
}

@media (hover: hover) {
  .float-round:hover {
    background-color: rgba(0, 0, 0, 0.65);
  }
}

/* Phones: just above the title instead (below). */
.trailer-btn-phone {
  display: none;
}

/* The player: the video over a dimmed page; tap outside it, ✕, Escape or Back to close. */
.trailer-overlay {
  position: fixed;
  inset: 0;
  z-index: 300;
  display: grid;
  place-items: center;
  padding: 1rem;
  background: rgba(0, 0, 0, 0.85);
  -webkit-backdrop-filter: blur(4px);
  backdrop-filter: blur(4px);
  animation: trailer-in 0.2s ease both;
}

@keyframes trailer-in {
  from {
    opacity: 0;
  }
}

.trailer-close {
  position: absolute;
  top: max(1rem, env(safe-area-inset-top));
  right: 1rem;
  width: 2.5rem;
  height: 2.5rem;
  display: grid;
  place-items: center;
  border-radius: 999px;
  color: var(--text);
  background: rgba(39, 39, 42, 0.9);
  border: 1px solid var(--glass-border-hover);
  cursor: pointer;
}

.trailer-close svg {
  width: 1.25rem;
  height: 1.25rem;
}

.trailer-frame {
  width: 100%;
  max-width: 64rem;
  aspect-ratio: 16 / 9;
  border-radius: 1rem;
  overflow: hidden;
  background: #000;
  box-shadow: 0 25px 50px rgba(0, 0, 0, 0.6), 0 0 0 1px var(--glass-border);
}

.trailer-frame iframe {
  display: block;
  width: 100%;
  height: 100%;
  border: 0;
}

/* A screenshot over the dimmed page (the trailer's overlay), with previous / next and a count. */
.overlay-shot {
  max-width: 100%;
  max-height: 85vh;
  border-radius: 0.75rem;
  box-shadow: 0 25px 50px rgba(0, 0, 0, 0.6);
}

.overlay-nav {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 2.5rem;
  height: 2.5rem;
  display: grid;
  place-items: center;
  border-radius: 999px;
  color: var(--text);
  background: rgba(39, 39, 42, 0.9);
  border: 1px solid var(--glass-border-hover);
  cursor: pointer;
  z-index: 1;
}

.overlay-nav.prev {
  left: 1rem;
}

.overlay-nav.next {
  right: 1rem;
}

.overlay-nav svg {
  width: 1.25rem;
  height: 1.25rem;
}

.overlay-count {
  position: absolute;
  bottom: max(1rem, env(safe-area-inset-bottom));
  left: 50%;
  transform: translateX(-50%);
  font-size: 0.85rem;
  color: rgba(255, 255, 255, 0.75);
  font-variant-numeric: tabular-nums;
}

/* ── Screenshots and similar games at the bottom: rows that scroll sideways (as on IgdbGame.vue) ── */
.strip-section {
  min-width: 0;
}

.shot-row,
.poster-row {
  display: flex;
  gap: 0.75rem;
  overflow-x: auto;
  scroll-snap-type: x proximity;
  /* Snap the first picture in line with the heading, not to the edge of the screen. */
  scroll-padding-inline: var(--container-padding);
  scrollbar-width: none;
  margin: 0 calc(-1 * var(--container-padding));
  padding: 0.25rem var(--container-padding) 0.75rem;
}

.shot-row::-webkit-scrollbar,
.poster-row::-webkit-scrollbar {
  display: none;
}

/* Room above the posters for their badges, which poke a little above the top edge, and their lift on hover. */
.poster-row {
  padding-top: 0.75rem;
  margin-top: -0.5rem;
}

.shot {
  flex: 0 0 auto;
  width: clamp(16rem, 30vw, 22rem);
  aspect-ratio: 16 / 9;
  padding: 0;
  border-radius: 0.75rem;
  overflow: hidden;
  border: 1px solid var(--glass-border);
  background: var(--bg-lighter);
  cursor: zoom-in;
  scroll-snap-align: start;
}

.shot img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 0.3s ease;
}

.poster {
  position: relative;
  flex: 0 0 auto;
  width: 9.5rem;
  scroll-snap-align: start;
  transition: transform 0.3s cubic-bezier(0.22, 1, 0.36, 1);
}

@media (hover: hover) {
  .shot:hover img {
    transform: scale(1.04);
  }

  .poster:hover {
    transform: translateY(-4px);
  }
}

.poster-cover {
  position: relative;
  aspect-ratio: 3 / 4;
  border-radius: 0.75rem;
  overflow: hidden;
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
  box-shadow: var(--glass-shadow);
  display: grid;
  place-items: center;
}

.poster-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.poster-emoji {
  font-size: 2.5rem;
}

.poster-title {
  margin-top: 0.5rem;
  font-size: 0.875rem;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.poster-line {
  margin-top: 0.1rem;
  font-size: 0.75rem;
  color: var(--text-muted);
}

.poster-link {
  position: absolute;
  inset: 0;
  z-index: 1;
}

.hero-byline {
  margin-top: 0.35rem;
  font-size: 1rem;
  color: rgba(248, 250, 252, 0.7);
  text-shadow: 0 1px 10px rgba(0, 0, 0, 0.6);
}

.hero-byline .maker-link {
  color: var(--text);
  font-weight: 600;
}

/* Developer and publisher links: plain text until hovered, then the accent colour and underlined (Popcornhour's
   "Directed by" link: text-foreground hover:text-primary hover:underline). */
.maker-link {
  color: inherit;
  text-decoration: none;
  text-underline-offset: 2px;
  transition: color 0.15s ease;
}

.maker-link:hover,
.maker-link:focus-visible {
  color: var(--primary);
  text-decoration: underline;
}

/* The facts beside the poster are for phones; wider screens have the byline and platform row. */
.hero-meta {
  display: none;
}

/* Under the title, as on Popcornhour: small muted text, each item after its icon (text-xs md:text-sm, size-3.5
   md:size-4 icons, gap-1.5 inside an item, gap-x-3 gap-y-1.5 between them). */
.hero-icons {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.375rem 0.75rem;
  margin-top: 0.75rem;
  font-size: 0.875rem;
  line-height: 1.25rem;
  color: var(--text-muted);
  text-shadow: 0 1px 10px rgba(0, 0, 0, 0.6);
}

.hero-icon-item {
  display: inline-flex;
  align-items: center;
  gap: 0.375rem;
  font-variant-numeric: tabular-nums;
}

.hero-icon {
  width: 1rem;
  height: 1rem;
  flex-shrink: 0;
}

/* The classification mark first in that row, at Popcornhour's size (size-8 md:size-10). */
.age-rating-mark {
  width: 2.5rem;
  height: 2.5rem;
  flex-shrink: 0;
}

/* A rating with no official mark ("RC"), as Popcornhour shows it. */
.age-rating-text {
  display: inline-flex;
  align-items: center;
  border-radius: 0.375rem;
  padding: 0.125rem 0.5rem;
  background: #3f3f46;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.025em;
  text-shadow: none;
}

/* Words for screen readers only. */
.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

/* Genre pills, as on Popcornhour: small, round, on a raised surface. */
.genre-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.genre-pill {
  font-size: 0.75rem;
  line-height: 1rem;
  padding: 0.25rem 0.75rem;
  border-radius: 999px;
  color: var(--text);
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
}

/* Scores bar, as on Popcornhour: a logo or badge and the score in each pill, every logo in the same box. */
.score-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.875rem;
}

.score-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.75rem;
  border-radius: 0.75rem;
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
}

.score-logo {
  width: 1.75rem;
  height: 1.75rem;
  flex-shrink: 0;
  object-fit: contain;
}

.score-badge {
  font-size: 10px;
  font-weight: 700;
  line-height: 1.4;
  padding: 0.125rem 0.375rem;
  border-radius: 0.25rem;
  letter-spacing: 0.02em;
}

.score-badge-igdb {
  color: #fff;
  background: #9147ff;
}

.score-value {
  font-weight: 600;
  color: var(--text);
  font-variant-numeric: tabular-nums;
}

.score-suffix {
  font-weight: 500;
  color: var(--text-muted);
}

/* IGN, GameSpot and OpenCritic link to the review or game page. */
a.score-pill {
  text-decoration: none;
  transition: border-color 0.15s ease, background-color 0.15s ease;
}

a.score-pill:hover {
  border-color: var(--glass-border-hover);
  background: rgba(63, 63, 70, 0.7);
}

/* Overview, as on Popcornhour: a plain heading and muted, roomy text. */
.hero-overview {
  max-width: 56rem;
}

/* How it plays (components/PlayModeChips.vue). */
.plays {
  max-width: 56rem;
}

/* How long to beat: one tile per time, on the same raised surface as the score pills. */
/* Stand-ins while scores and times load: the real thing's shape and size, its words hidden, softly pulsing. */
.score-pill.ghost,
.ttb.ghost .ttb-item {
  animation: ghost-pulse 1.6s ease-in-out infinite;
}

.score-pill.ghost > *,
.ttb.ghost .ttb-item > *,
.ttb.ghost .ttb-source {
  visibility: hidden;
}

@keyframes ghost-pulse {
  50% {
    opacity: 0.45;
  }
}

@media (prefers-reduced-motion: reduce) {
  .score-pill.ghost,
  .ttb.ghost .ttb-item,
  .hero.art-pending .hero-backdrop {
    animation: none;
  }
}

.ttb-list {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 0;
}

.ttb-item {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
  min-width: 7.5rem;
  padding: 0.5rem 0.85rem;
  border-radius: 0.75rem;
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
}

.ttb-item dt {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.ttb-item dd {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--text);
}

.ttb-source {
  margin: 0.5rem 0 0;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.ttb-source a {
  color: inherit;
  text-decoration: underline;
  text-underline-offset: 2px;
}

.ttb-source a:hover {
  color: var(--text);
}

.hero-overview-title {
  font-size: 1.125rem;
  line-height: 1.75rem;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 0.5rem;
}

.hero-overview .description-text {
  font-size: 1rem;
  line-height: 1.625;
  color: var(--text-muted);
}

/* Walkthrough guide: IGN's chapters as a list of rows, each linking out; a chapter's parts fold out beneath it. */
.walkthrough {
  max-width: 56rem;
}

.wt-list,
.wt-parts {
  list-style: none;
  margin: 0;
  padding: 0;
}

.wt-list {
  border-radius: 0.75rem;
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border);
  overflow: hidden;
}

.wt-chapter + .wt-chapter {
  border-top: 1px solid var(--glass-border);
}

.wt-row {
  display: flex;
  align-items: center;
}

.wt-link {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 0.6rem 0.85rem;
  color: var(--text);
  text-decoration: none;
}

.wt-link:hover,
.wt-link:focus-visible {
  background: rgba(63, 63, 70, 0.45);
}

.wt-num {
  flex-shrink: 0;
  min-width: 1.5rem;
  font-size: 0.8rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--text-muted);
}

.wt-title {
  flex: 1 1 auto;
  min-width: 0;
  font-size: 0.95rem;
  overflow-wrap: anywhere;
}

.wt-arrow {
  flex-shrink: 0;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.wt-parts-toggle {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  align-self: stretch;
  padding: 0 0.85rem;
  background: none;
  border: none;
  border-left: 1px solid var(--glass-border);
  color: var(--text-muted);
  font: inherit;
  font-size: 0.8rem;
  cursor: pointer;
}

.wt-parts-toggle:hover {
  color: var(--text);
}

.wt-chevron {
  width: 1rem;
  height: 1rem;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
  transition: transform 0.15s ease;
}

.wt-chevron.open {
  transform: rotate(180deg);
}

.wt-parts {
  padding: 0 0.85rem 0.6rem 3.1rem;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.wt-parts a {
  font-size: 0.875rem;
  color: var(--text-muted);
  text-decoration: none;
}

.wt-parts a:hover {
  color: var(--text);
  text-decoration: underline;
  text-underline-offset: 2px;
}

/* Labelled rows under the overview (Genres, Platform, …). */
.hero-facts {
  max-width: 75ch;
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  padding-top: 1rem;
  border-top: 1px solid var(--glass-border);
}

.hero-fact {
  display: grid;
  grid-template-columns: 7.5rem minmax(0, 1fr);
  align-items: baseline;
  gap: 1rem;
}

.hero-fact dt {
  font-size: 0.75rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-muted);
}

.hero-fact dd {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem 0.9rem;
}

.fact-tag {
  font-size: 0.9rem;
  font-weight: 500;
  padding-bottom: 1px;
  border-bottom: 1px solid rgba(248, 250, 252, 0.35);
}

.fact-tag.strong {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  border: 1px solid rgba(248, 250, 252, 0.3);
  border-radius: 0.4rem;
  padding: 0.05rem 0.55rem;
}

.fact-icon {
  width: 1.2em;
  height: 1.2em;
  flex-shrink: 0;
  opacity: 0.85;
}

/* Wishlist and Status: two big round buttons side by side, as on a Popcornhour show's page. */
.track-bar {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.75rem;
  max-width: 28rem;
}

.track-bar.single {
  grid-template-columns: 1fr;
  max-width: 13.6rem;
}

.track-btn {
  height: 48px;
  width: 100%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  border-radius: 999px;
  border: 1px solid var(--glass-border-hover);
  background: var(--bg-lighter);
  color: var(--text);
  font: inherit;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.2s ease, border-color 0.2s ease, color 0.2s ease;
  -webkit-tap-highlight-color: transparent;
}

.track-btn:hover {
  border-color: color-mix(in srgb, var(--primary) 50%, transparent);
}

.track-btn.on {
  background: color-mix(in srgb, var(--primary) 20%, transparent);
  border-color: color-mix(in srgb, var(--primary) 50%, transparent);
  color: var(--primary);
}

.track-btn.primary {
  background: var(--primary);
  border-color: var(--primary);
  color: #fff;
  text-decoration: none;
}

.track-btn.primary:hover {
  background: color-mix(in srgb, var(--primary) 85%, white);
}

.track-btn:disabled,
.track-btn.disabled {
  opacity: 0.7;
  pointer-events: none;
}

.track-btn svg,
.status-item svg {
  width: 1rem;
  height: 1rem;
  flex-shrink: 0;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.track-btn .track-chevron {
  opacity: 0.7;
}

.status-list {
  min-width: 11rem;
}

.menu-item.status-item {
  display: flex;
  align-items: center;
  gap: 0.55rem;
}

.menu-item.status-item.active {
  color: var(--primary);
}

.status-item .status-check {
  margin-left: auto;
}

/* ── Menus (<details>) ──────────────────────────────────────────────────────────────────────── */
.menu {
  position: relative;
}

.menu > summary {
  list-style: none;
  cursor: pointer;
  user-select: none;
}

.menu > summary::-webkit-details-marker {
  display: none;
}

.menu-trigger.disabled {
  opacity: 0.65;
  pointer-events: none;
}

.menu-list {
  position: absolute;
  left: 0;
  right: 0;
  top: calc(100% + 0.35rem);
  z-index: 25;
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
  padding: 0.3rem;
  background: color-mix(in srgb, var(--menu-bg) 97%, transparent);
  border: 1px solid var(--glass-border-hover);
  border-radius: 0.65rem;
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.5);
  animation: menu-in 0.14s ease-out;
  /* Its height is capped to the room on screen when it opens (onMenuToggle); past that it scrolls. */
  overflow-y: auto;
  overscroll-behavior: contain;
}

/* Not enough room below its button: the menu opens upward instead. */
.menu.menu-up > .menu-list {
  top: auto;
  bottom: calc(100% + 0.35rem);
  animation-name: menu-in-up;
}

@keyframes menu-in-up {
  from {
    opacity: 0;
    transform: translateY(4px);
  }
}

.menu-list-end {
  left: auto;
  min-width: 220px;
  max-width: min(88vw, 280px);
}

@keyframes menu-in {
  from {
    opacity: 0;
    transform: translateY(-4px);
  }
}

.menu-item {
  display: block;
  width: 100%;
  text-align: left;
  background: transparent;
  border: none;
  color: var(--text);
  font: inherit;
  font-size: 0.85rem;
  text-decoration: none;
  padding: 0.5rem 0.6rem;
  border-radius: 0.4rem;
  cursor: pointer;
}

.menu-item:hover:not(:disabled) {
  background: var(--bg-lighter);
}

.menu-divider {
  border: none;
  border-top: 1px solid var(--glass-border);
  margin: 0.2rem 0;
}

/* ── Cover ──────────────────────────────────────────────────────────────────────────────────── */
.cover-large {
  aspect-ratio: 3/4;
  background: linear-gradient(to bottom, rgba(255, 255, 255, 0.05), rgba(0, 0, 0, 0.4));
  border-radius: 0.75rem;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
  box-shadow: inset 0 2px 10px rgba(0, 0, 0, 0.3);
}

.cover-emoji {
  font-size: 6rem;
}

/* As big as fits in the box, keeping its shape: the element is exactly the picture (no empty bars), so the cover
   flying in from the grid lands on the picture itself. */
.cover-image {
  max-width: 100%;
  max-height: 100%;
  width: auto;
  height: auto;
  object-fit: contain;
  background: transparent;
  display: block;
}

.cover-menu-trigger {
  width: 100%;
  justify-content: space-between;
  min-height: 40px;
  padding: 0.5rem 0.85rem;
  font-size: 0.85rem;
}

.chevron {
  font-size: 0.75rem;
  color: var(--text-muted);
  transition: transform 0.2s;
}

.cover-menu[open] .chevron {
  transform: rotate(180deg);
}

/* ── Photos ─────────────────────────────────────────────────────────────────────────────────── */
.photo-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.5rem;
}

.photo {
  position: relative;
  aspect-ratio: 1;
  border-radius: 0.6rem;
  overflow: hidden;
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--glass-border);
}

.photo-open {
  display: block;
  width: 100%;
  height: 100%;
  padding: 0;
  border: none;
  background: none;
  cursor: zoom-in;
}

.photo-open img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.photo-badge {
  position: absolute;
  top: 0.3rem;
  left: 0.3rem;
  font-size: 0.6rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  padding: 0.1rem 0.35rem;
  border-radius: 0.3rem;
  background: var(--primary);
  color: #fff;
  pointer-events: none;
}

.photo-actions {
  position: absolute;
  right: 0.25rem;
  bottom: 0.25rem;
  display: flex;
  gap: 0.25rem;
}

.photo-actions .icon-btn {
  width: 26px;
  height: 26px;
  font-size: 0.72rem;
}

/* With a mouse, the buttons only show on hover so the photos stay clean. */
@media (hover: hover) {
  .photo-actions {
    opacity: 0;
    transition: opacity 0.15s;
  }
  .photo:hover .photo-actions,
  .photo:focus-within .photo-actions {
    opacity: 1;
  }
}

.photo-add {
  aspect-ratio: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.1rem;
  border-radius: 0.6rem;
  border: 1px dashed var(--glass-border-hover);
  background: transparent;
  color: var(--text-muted);
  font: inherit;
  font-size: 0.75rem;
  cursor: pointer;
  transition: border-color 0.2s, color 0.2s, background-color 0.2s;
}

.photo-add:hover:not(:disabled) {
  border-color: var(--primary);
  color: var(--text);
  background: color-mix(in srgb, var(--primary) 8%, transparent);
}

.photo-add-icon {
  font-size: 1.4rem;
  line-height: 1;
}

/* ── Value strip ────────────────────────────────────────────────────────────────────────────── */
.value-strip {
  display: flex;
  flex-wrap: wrap;
  align-items: stretch;
  gap: 0;
  padding: 0;
  overflow: hidden;
}

.stat {
  flex: 1 0 auto;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 0.3rem;
  padding: 1rem 1.25rem;
  min-width: 0;
  border-left: 1px solid var(--glass-border);
}

.stat:first-child {
  border-left: none;
}

.stat-primary {
  flex: 2 0 220px;
  background: color-mix(in srgb, var(--primary) 9%, transparent);
}

.stat-label {
  font-size: 0.72rem;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-muted);
}

.stat-row {
  display: flex;
  align-items: baseline;
  gap: 0.75rem;
}

.stat-num {
  font-size: 1.25rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.stat-primary .stat-num {
  font-size: 1.75rem;
  letter-spacing: -0.02em;
}

.value-edit {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.value-edit-prefix {
  font-size: 1.25rem;
  font-weight: 700;
}

.value-edit-input {
  width: 7.5rem;
  padding: 0.35rem 0.6rem;
  font-size: 1.1rem;
  font-weight: 600;
  border-radius: 0.55rem;
}

.pl-pill {
  align-self: flex-start;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.25rem 0.7rem;
  border-radius: 999px;
  font-weight: 700;
  font-size: 0.95rem;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.pl-pct {
  font-size: 0.75rem;
  font-weight: 600;
  opacity: 0.8;
}

.pl-pill.profit {
  background: rgba(52, 211, 153, 0.15);
  color: #34d399;
  border: 1px solid rgba(52, 211, 153, 0.3);
}

.pl-pill.loss {
  background: rgba(239, 68, 68, 0.15);
  color: #f87171;
  border: 1px solid rgba(239, 68, 68, 0.3);
}

/* ── Detail cards ───────────────────────────────────────────────────────────────────────────── */
.info-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 1.25rem;
  align-items: start;
}

.details-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.9rem 1rem;
}

.detail-item {
  min-width: 0;
  overflow-wrap: anywhere;
}

.detail-item.wide {
  grid-column: 1 / -1;
}

.detail-item dt {
  font-size: 0.72rem;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 0.15rem;
}

.detail-item dd {
  font-weight: 500;
}

.detail-item.mono dd {
  font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  font-size: 0.92rem;
  letter-spacing: 0.04em;
}

.prose {
  line-height: 1.65;
  color: rgba(248, 250, 252, 0.88);
  overflow-wrap: anywhere;
}

.notes-text {
  white-space: pre-line;
}

.description-text.clamped {
  display: -webkit-box;
  -webkit-line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* ── Prices ─────────────────────────────────────────────────────────────────────────────────── */
.price-actions {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.spin {
  display: inline-block;
  animation: pulse 1.2s infinite ease-in-out;
}

.price-tiles {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.6rem;
}

.price-tile {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  padding: 0.75rem 0.9rem;
  border-radius: 0.75rem;
  background: rgba(0, 0, 0, 0.22);
  border: 1px solid var(--glass-border);
  min-width: 0;
}

.price-tile.relevant {
  border-color: rgba(16, 185, 129, 0.45);
  background: rgba(16, 185, 129, 0.08);
}

.p-label {
  font-size: 0.7rem;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.p-yours {
  color: var(--success);
  text-transform: none;
  letter-spacing: 0;
}

.p-val {
  font-size: 1.35rem;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.price-tile.relevant .p-val {
  color: #34d399;
}

.p-delta {
  font-size: 0.72rem;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.p-delta.up {
  color: #34d399;
}

.p-delta.down {
  color: #f87171;
}

.price-meta {
  margin-top: 0.6rem;
  font-size: 0.75rem;
  color: var(--text-muted);
}

.notice {
  margin-top: 0.9rem;
  padding: 0.8rem 0.9rem;
  border-radius: 0.7rem;
  border: 1px solid var(--glass-border);
  background: rgba(255, 255, 255, 0.03);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.6rem;
  font-size: 0.88rem;
}

.notice-error {
  border-color: rgba(239, 68, 68, 0.35);
  background: rgba(239, 68, 68, 0.07);
  color: #fca5a5;
}

.notice-suggestion {
  border-color: color-mix(in srgb, var(--primary) 40%, transparent);
  background: color-mix(in srgb, var(--primary) 8%, transparent);
}

.notice-sub {
  margin-top: 0.2rem;
  font-size: 0.78rem;
  color: var(--text-muted);
}

.notice-actions,
.link-row {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
}

.link-row {
  width: 100%;
}

.link-row .btn {
  text-decoration: none;
}

.price-chart-wrapper {
  position: relative;
  height: 260px;
  margin-top: 1rem;
}

.chart-hint {
  margin-top: 0.9rem;
}

.empty-chart-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  padding: 2rem 1.25rem;
  margin-top: 0.25rem;
  background: rgba(0, 0, 0, 0.2);
  border: 1px dashed var(--glass-border);
  border-radius: 0.75rem;
}

.empty-chart-state .icon {
  font-size: 2rem;
  margin-bottom: 0.5rem;
}

.empty-chart-state h4 {
  font-size: 1rem;
  margin-bottom: 0.3rem;
}

.empty-chart-state p {
  font-size: 0.85rem;
  color: var(--text-muted);
  max-width: 340px;
  line-height: 1.45;
}

.source-pill {
  display: inline-block;
  padding: 0.05rem 0.4rem;
  border-radius: 0.3rem;
  font-size: 0.65rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-left: 0.35rem;
  vertical-align: middle;
  background: rgba(255, 255, 255, 0.08);
  color: var(--text-muted);
}

.source-pill.source-pricecharting { background: rgba(96, 165, 250, 0.15); color: #60a5fa; }
.source-pill.source-manual { background: rgba(52, 211, 153, 0.15); color: #34d399; }
.source-pill.source-ebay { background: rgba(251, 146, 60, 0.15); color: #fb923c; }

.advanced-price-tools {
  margin-top: 1.25rem;
  border-top: 1px solid var(--glass-border);
  padding-top: 0.9rem;
}

.advanced-price-tools > summary {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.85rem;
  color: var(--text-muted);
  cursor: pointer;
  list-style: none;
  user-select: none;
}

.advanced-price-tools > summary::-webkit-details-marker {
  display: none;
}

.advanced-price-tools > summary::before {
  content: '▸';
  font-size: 0.75rem;
  transition: transform 0.2s;
}

.advanced-price-tools[open] > summary::before {
  transform: rotate(90deg);
}

.advanced-price-tools > summary:hover {
  color: var(--text);
}

.manual-entry {
  margin-top: 1rem;
}

.manual-entry-label {
  font-size: 0.78rem;
  color: var(--text-muted);
  margin-bottom: 0.5rem;
}

.manual-entry-fields {
  display: flex;
  gap: 0.6rem;
  flex-wrap: wrap;
  align-items: flex-end;
}

.manual-field {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.manual-field input {
  width: 100px;
  padding: 0.4rem 0.55rem;
  font-size: 0.9rem;
  border-radius: 0.55rem;
}

.price-log {
  list-style: none;
  margin-top: 1rem;
  display: flex;
  flex-direction: column;
}

.price-log-row {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.45rem 0;
  border-bottom: 1px dashed var(--glass-border);
  font-size: 0.82rem;
}

.price-log-row:last-child {
  border-bottom: none;
}

.price-log-date {
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}

.price-log-row .source-pill {
  margin-left: 0;
}

.price-log-values {
  margin-left: auto;
  text-align: right;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.price-log-row .icon-btn {
  width: 26px;
  height: 26px;
  background: transparent;
  backdrop-filter: none;
}

/* Walkthrough picker: a search box over the IGN guides found, each a row like the chapters. */
.modal.wt-picker {
  width: min(560px, 100%);
}

.wt-picker-search {
  display: flex;
  gap: 0.5rem;
  margin-bottom: 0.75rem;
}

.wt-picker-search input {
  flex: 1 1 auto;
  min-width: 0;
}

.wt-picker-hint {
  margin: 0 0 0.5rem;
  font-size: 0.82rem;
}

.wt-option {
  border: none;
  background: none;
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.wt-option:disabled {
  cursor: progress;
  opacity: 0.7;
}

.wt-option .wt-title {
  white-space: normal;
}

.wt-option-meta {
  display: block;
  margin-top: 0.15rem;
  font-size: 0.75rem;
  color: var(--text-muted);
  overflow-wrap: anywhere;
}

.wt-current {
  flex: none;
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--primary);
}

a.wt-parts-toggle {
  text-decoration: none;
}

.wt-change {
  font-size: inherit;
}

/* ── Modals ─────────────────────────────────────────────────────────────────────────────────── */
.modal-backdrop {
  position: fixed;
  inset: 0;
  z-index: 120;
  display: grid;
  place-items: center;
  padding: 1rem;
  background: rgba(2, 6, 23, 0.78);
  backdrop-filter: blur(4px);
}

.modal {
  width: min(940px, 96vw);
  max-height: min(85vh, 900px);
  overflow: auto;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.75rem;
}

.modal-search {
  margin-bottom: 0.75rem;
}

.cover-gallery-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
  gap: 0.65rem;
}

.cover-gallery-item {
  border: 1px solid var(--glass-border);
  background: var(--bg);
  border-radius: 0.5rem;
  overflow: hidden;
  text-align: left;
  padding: 0;
  color: var(--text);
  cursor: pointer;
  display: flex;
  flex-direction: column;
  transition: border-color 0.2s;
}

.cover-gallery-item:hover {
  border-color: var(--primary);
}

.cover-gallery-item img {
  width: 100%;
  aspect-ratio: 3 / 4;
  object-fit: contain;
  background: rgba(15, 23, 42, 0.7);
}

.cover-gallery-item span {
  font-size: 0.72rem;
  padding: 0.45rem 0.5rem 0.5rem;
  word-break: break-word;
}

.lightbox {
  cursor: zoom-out;
}

.lightbox-img {
  max-width: min(92vw, 1100px);
  max-height: 86vh;
  object-fit: contain;
  border-radius: 0.6rem;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.6);
}

.lightbox-close {
  position: fixed;
  top: 1rem;
  right: 1rem;
  width: 38px;
  height: 38px;
  font-size: 1rem;
}

/* ── Responsive ─────────────────────────────────────────────────────────────────────────────── */
@media (max-width: 1100px) {
  .detail-layout {
    grid-template-columns: minmax(0, 1fr) 250px;
  }
}

@media (max-width: 900px) {
  .detail-layout {
    grid-template-columns: minmax(0, 1fr);
  }

  /* One column: photos go after everything else. */
  .side-column {
    grid-column: 1;
    grid-row: 2;
    position: static;
  }

  .photo-grid {
    grid-template-columns: repeat(auto-fill, minmax(90px, 1fr));
  }

  .hero-content {
    grid-template-columns: 170px minmax(0, 1fr);
    gap: 1.5rem;
  }

  .hero-info {
    padding-top: 2.25rem;
  }
}

/* At this width App.vue pads the page down by the status bar (there's no top bar). The hero is pulled up under it
   too, so the artwork runs to the very top of the screen like Popcornhour; the picture grows by the same amount so
   none of it is lost behind the status bar. */
@media (max-width: 768px) {
  .hero {
    margin-top: calc(-1 * var(--container-padding) - env(safe-area-inset-top));
  }

  .hero-backdrop {
    height: calc(clamp(170px, 22vw, 280px) + env(safe-area-inset-top));
  }

  .hero.has-art .hero-backdrop {
    height: calc(clamp(240px, 42vw, 520px) + env(safe-area-inset-top));
  }

  .float-back {
    display: flex;
  }

  /* Level with the Back button, clear of the status bar. */
  .hero-corner {
    top: max(0.75rem, env(safe-area-inset-top));
  }
}

@media (max-width: 639px) {
  .trailer-btn-wide {
    display: none;
  }

  /* As far in from the right as Back is from the left. */
  .hero-corner {
    right: 0.75rem;
  }

  .trailer-btn-phone {
    display: inline-flex;
    position: absolute;
    right: 0;
    bottom: 100%;
    margin-bottom: 25px;
    z-index: 2;
    padding: 0.5rem 1rem;
    font-size: 0.8rem;
  }

  /* The page's side padding is 1rem here (style.css), not --container-padding. */
  .hero {
    margin: calc(-1rem - env(safe-area-inset-top)) -1rem 0;
  }

  .hero.has-art .hero-backdrop {
    height: calc(62vw + env(safe-area-inset-top)); /* about 16:10 of a phone screen, plus the status bar */
  }

  .hero-backdrop {
    height: calc(150px + env(safe-area-inset-top));
  }

  /* Small poster beside the title (like Popcornhour on a phone); everything else full width below. */
  .hero-content,
  .hero.has-art .hero-content {
    grid-template-columns: 112px minmax(0, 1fr);
    gap: 1rem;
    padding: 0 1rem;
    margin-top: -4rem;
  }

  .hero-info {
    display: contents;
  }

  /* Poster and heading side by side; everything else full width below, in page order. */
  .hero-poster { grid-column: 1; grid-row: 1; }
  /* Centred beside the poster, like Popcornhour. */
  .hero-heading { grid-column: 2; grid-row: 1; align-self: center; }
  .genre-pills,
  .score-bar,
  .track-bar,
  .ttb,
  .plays,
  .hero-overview,
  .walkthrough,
  .hero-facts { grid-column: 1 / -1; }

  /* Full width, as Popcornhour's two buttons on a phone. */
  .track-bar { max-width: none; }

  /* The three times share one row; one or two keep a third each rather than stretching across it. */
  .ttb-item { flex: 1 1 0; min-width: 0; max-width: calc((100% - 1rem) / 3); padding: 0.45rem 0.6rem; }

  /* A little tighter so more score pills fit on one line. */
  .score-pill { gap: 0.375rem; padding: 0.375rem 0.5rem; }
  .score-logo { width: 1.5rem; height: 1.5rem; }

  .hero-title { font-size: 1.35rem; }

  /* Popcornhour's phone size: text-xs and size-3.5 icons. */
  .hero-icons { margin-top: 0.5rem; font-size: 0.75rem; line-height: 1rem; }
  .hero-icon { width: 0.875rem; height: 0.875rem; }
  .age-rating-mark { width: 2rem; height: 2rem; }

  /* Beside the poster: title, then the date and time, then platform (unlabelled), developer and publisher. */
  .hero-byline,
  .hero-facts.desktop-only,
  .hero-fact.desktop-only {
    display: none;
  }

  .hero-meta {
    display: flex;
    flex-direction: column;
    gap: 0.3rem;
    margin-top: 0.6rem;
  }

  /* "Developed by Insomnia": label and value on one line, wrapping like a sentence if the name is long. */
  .hero-meta-row {
    display: block;
    line-height: 1.25;
  }

  .hero-meta dt {
    display: inline;
    margin-right: 0.3em;
    font-size: 0.62rem;
    font-weight: 500;
    letter-spacing: 0.08em;
    color: var(--text-muted);
  }

  .hero-meta dd {
    display: inline;
    margin: 0;
    font-size: 0.85rem;
    font-weight: 500;
    line-height: 1.25;
    overflow-wrap: anywhere;
    text-shadow: 0 1px 10px rgba(0, 0, 0, 0.6);
  }

  .hero-fact { grid-template-columns: 5.5rem minmax(0, 1fr); gap: 0.75rem; }
  .hero-fact { grid-template-columns: 5.5rem minmax(0, 1fr); gap: 0.75rem; }

  .cover-emoji {
    font-size: 3rem;
  }

  /* The cover menu shrinks to a camera button on the poster's corner. */
  .cover-menu {
    position: absolute;
    right: 0.35rem;
    bottom: 0.35rem;
  }

  .cover-menu-trigger {
    width: 34px;
    min-height: 34px;
    height: 34px;
    padding: 0;
    justify-content: center;
    border-radius: 999px;
    background: rgba(0, 0, 0, 0.6);
  }

  .cover-menu-trigger .cover-menu-label,
  .cover-menu-trigger .chevron {
    display: none;
  }

  .cover-menu .menu-list {
    right: auto;
    min-width: 230px;
  }
}

@media (max-width: 639px) {
  .stat {
    flex: 1 1 40%;
    padding: 0.85rem 1rem;
    border-left: none;
    border-top: 1px solid var(--glass-border);
  }

  .stat-primary {
    flex-basis: 100%;
    border-top: none;
  }

  .stat-primary .stat-num {
    font-size: 1.5rem;
  }

  .pl-pill {
    font-size: 0.85rem;
    padding: 0.2rem 0.55rem;
    flex-wrap: wrap;
    white-space: normal;
  }

  .price-tiles {
    gap: 0.4rem;
  }

  .price-tile {
    padding: 0.6rem 0.65rem;
  }

  .p-val {
    font-size: 1.05rem;
  }

  .manual-entry-fields {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }

  .manual-field input {
    width: 100%;
  }

  .manual-entry-fields > .btn {
    grid-column: 1 / -1;
  }

  .price-log-row {
    flex-wrap: wrap;
  }
}
</style>
