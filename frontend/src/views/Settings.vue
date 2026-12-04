<template>
  <!-- One page of the app's settings (/settings/<section>), opened from the Settings menu (MoreMenu.vue), as
       Popcornhour's Settings pages: a "Settings" back link, the page's title and a line under it, then the page. -->
  <div v-if="current" class="container settings-page">
    <header class="settings-header mb-3">
      <div>
        <button type="button" class="settings-back" @click="goBack">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m12 19-7-7 7-7" /><path d="M19 12H5" /></svg>
          Settings
        </button>
        <h1>{{ current.title }}</h1>
        <p class="text-muted">{{ current.hint }}</p>
      </div>
      <button v-if="section === 'overview'" @click="loadInfo" class="btn btn-secondary btn-small" :disabled="infoLoading">
        {{ infoLoading ? 'Refreshing…' : 'Refresh' }}
      </button>
    </header>

    <div class="settings-stack">
      <section v-if="section === 'overview'" class="card settings-section">
        <div class="kpi-grid">
          <div class="kpi-card">
            <label>Providers</label>
            <div class="kpi-value">{{ providersConfigured }}/{{ providersTotal }}</div>
          </div>
          <div class="kpi-card">
            <label>Cover Coverage</label>
            <div class="kpi-value">{{ coverCoverage.toFixed(1) }}%</div>
            <div class="coverage-track"><div class="coverage-fill" :style="{ width: `${coverCoverage}%` }" /></div>
          </div>
          <div class="kpi-card">
            <label>Items</label>
            <div class="kpi-value">{{ info.total_items ?? 0 }}</div>
            <div class="kpi-sub">{{ info.game_items ?? 0 }} games · {{ info.non_game_items ?? 0 }} other items</div>
          </div>
          <div class="kpi-card">
            <label>Storage</label>
            <div class="kpi-value">{{ info.db_size || '—' }}</div>
            <div class="kpi-sub">Uploads: {{ info.uploads_size || '—' }}</div>
          </div>
        </div>

        <div v-if="setupHints.length" class="setup-hints mt-2">
          <div class="hint-title">Recommended next steps</div>
          <ul class="hint-list">
            <li v-for="hint in setupHints" :key="hint">{{ hint }}</li>
          </ul>
        </div>

        <div class="info-grid mt-2">
          <div class="info-item">
            <label>Version</label>
            <span>{{ info.version || '—' }}</span>
          </div>
          <div class="info-item">
            <label>Total Items</label>
            <span>{{ info.total_items ?? '—' }}</span>
          </div>
          <div class="info-item">
            <label>Covered Items</label>
            <span>{{ info.covered_items ?? '—' }}</span>
          </div>
          <div class="info-item">
            <label>Missing Covers</label>
            <span>{{ info.missing_covers ?? '—' }}</span>
          </div>
          <div class="info-item">
            <label>Platforms</label>
            <span>{{ info.platforms_count ?? '—' }}</span>
          </div>
          <div class="info-item">
            <label>Wishlist Items</label>
            <span>{{ info.wishlist_count ?? '—' }}</span>
          </div>
        </div>
      </section>

      <section v-if="section === 'appearance'" class="card settings-section">
        <p class="text-muted appearance-hint">Saved on this device, so your phone and computer can differ.</p>

        <!-- Popcornhour's Settings -> Appearance: Theme, Liquid glass, then the accent colour. -->
        <p class="appearance-label">Theme</p>
        <div role="radiogroup" aria-label="Theme" class="theme-cards">
          <button
            v-for="t in THEMES"
            :key="t.id"
            type="button"
            role="radio"
            :aria-checked="uiPrefs.theme === t.id"
            class="theme-card"
            :class="{ active: uiPrefs.theme === t.id }"
            @click="setPref({ theme: t.id })"
          >
            <!-- A tiny picture of the theme: its page colour with a card and a pill on it. -->
            <span class="theme-card-pic" aria-hidden="true" :style="{ background: t.swatch }">
              <span class="theme-card-bar" :style="{ background: t.card }"></span>
              <span class="theme-card-pill" :style="{ borderColor: t.edge }"></span>
              <span v-if="uiPrefs.theme === t.id" class="theme-card-tick">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5" /></svg>
              </span>
            </span>
            <span class="theme-card-name">{{ t.name }}</span>
            <span class="theme-card-hint">{{ t.hint }}</span>
          </button>
        </div>

        <label class="glass-toggle mt-2">
          <span>
            <span class="glass-toggle-title">Liquid glass</span>
            <span class="glass-toggle-hint">Frosted, see-through panels over a soft glow of your colour.</span>
          </span>
          <input type="checkbox" role="switch" :checked="uiPrefs.glass" @change="setPref({ glass: $event.target.checked })" />
        </label>

        <label class="glass-toggle mt-2">
          <span>
            <span class="glass-toggle-title">Compact</span>
            <span class="glass-toggle-hint">Tighter buttons, fields and cards, so more fits on the screen.</span>
          </span>
          <input
            type="checkbox"
            role="switch"
            :checked="uiPrefs.density === 'compact'"
            @change="setPref({ density: $event.target.checked ? 'compact' : 'comfortable' })"
          />
        </label>

        <label class="glass-toggle mt-2">
          <span>
            <span class="glass-toggle-title">Console photos</span>
            <span class="glass-toggle-hint">Product photos of the consoles on My Collection, instead of icons.</span>
          </span>
          <input
            type="checkbox"
            role="switch"
            :checked="uiPrefs.consolePhotos"
            @change="setPref({ consolePhotos: $event.target.checked })"
          />
        </label>

        <p class="appearance-label mt-2">Accent colour</p>
        <div role="radiogroup" aria-label="Accent colour" class="accent-dots">
          <button
            v-for="a in ACCENTS"
            :key="a.id"
            type="button"
            role="radio"
            :aria-checked="uiPrefs.accent === a.id"
            :aria-label="a.name"
            :title="a.name"
            class="accent-dot"
            :class="{ active: uiPrefs.accent === a.id }"
            :style="{ background: `oklch(0.70 0.16 ${a.hue})` }"
            @click="setPref({ accent: a.id })"
          >
            <svg v-if="uiPrefs.accent === a.id" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5" /></svg>
          </button>
        </div>

        <div class="detail-sections mt-2">
          <h3>Show on the detail page</h3>
          <div class="detail-section-checks">
            <label v-for="section in DETAIL_SECTIONS" :key="section.key" class="detail-section-check">
              <input
                type="checkbox"
                :checked="uiPrefs.detailSections[section.key]"
                @change="onDetailSectionChange(section.key, $event)"
              />
              {{ section.label }}
            </label>
          </div>
        </div>

        <label class="glass-toggle mt-2">
          <span>
            <span class="glass-toggle-title">Price links</span>
            <span class="glass-toggle-hint">Price Browser, eBay sold listings and PriceCharting in an item's ⋮ menu.</span>
          </span>
          <input
            type="checkbox"
            role="switch"
            :checked="uiPrefs.priceLinks"
            @change="setPref({ priceLinks: $event.target.checked })"
          />
        </label>
      </section>

      <section v-if="section === 'providers'" class="card settings-section">
        <div class="info-grid mb-2">
          <div class="info-item">
            <label>IGDB</label>
            <span :class="info.igdb_configured ? 'status-ok' : 'status-error'">
              {{ info.igdb_configured ? 'Configured' : 'Not configured' }}
            </span>
          </div>
          <div v-if="info.pricecharting_configured" class="info-item">
            <label>PriceCharting</label>
            <span class="status-ok">Configured</span>
          </div>
          <div class="info-item">
            <label>eBay</label>
            <span :class="info.ebay_configured ? 'status-ok' : 'status-warn'">
              {{ info.ebay_configured ? 'Configured' : (info.ebay_client_id_set ? 'Client secret missing' : 'Client ID missing') }}
            </span>
          </div>
          <div class="info-item">
            <label>RAWG</label>
            <span :class="info.rawg_configured ? 'status-ok' : 'status-warn'">
              {{ info.rawg_configured ? 'Configured' : 'API key missing' }}
            </span>
          </div>
          <div class="info-item">
            <label>OpenCritic</label>
            <span :class="info.opencritic_configured ? 'status-ok' : 'status-warn'">
              {{ info.opencritic_configured ? 'Configured' : 'API key missing' }}
            </span>
          </div>
          <div class="info-item">
            <label>Admin Guard</label>
            <span :class="info.admin_key_configured ? 'status-ok' : 'status-warn'">
              {{ info.admin_key_configured ? 'API key protection enabled' : 'Local-only protection active' }}
            </span>
          </div>
        </div>

        <p class="text-muted mb-2">Provider credentials are stored server-side. Values are write-only in the UI.</p>
        <div class="secrets-grid">
          <div class="form-group mb-0">
            <label>Admin API Key (local browser)</label>
            <input
              v-model.trim="localAdminKey"
              type="password"
              autocomplete="off"
              placeholder="Used for protected admin actions"
            />
            <div class="secret-actions mt-2">
              <button @click="saveLocalAdminKey" class="btn btn-secondary btn-small">Save Local Key</button>
              <button @click="clearLocalAdminKey" class="btn btn-secondary btn-small">Clear</button>
            </div>
          </div>
          <div class="form-group mb-0">
            <label>IGDB Client ID</label>
            <input v-model.trim="secretsForm.igdb_client_id" type="text" autocomplete="off" placeholder="Leave empty to keep current value" />
            <label class="clear-check"><input v-model="secretsForm.clear_igdb_client_id" type="checkbox" /> Clear stored value</label>
          </div>
          <div class="form-group mb-0">
            <label>IGDB Client Secret</label>
            <input v-model.trim="secretsForm.igdb_client_secret" type="password" autocomplete="new-password" placeholder="Leave empty to keep current value" />
            <label class="clear-check"><input v-model="secretsForm.clear_igdb_client_secret" type="checkbox" /> Clear stored value</label>
          </div>
          <div class="form-group mb-0">
            <label>eBay Client ID</label>
            <input v-model.trim="secretsForm.ebay_client_id" type="text" autocomplete="off" placeholder="Leave empty to keep current value" />
            <label class="clear-check"><input v-model="secretsForm.clear_ebay_client_id" type="checkbox" /> Clear stored value</label>
          </div>
          <div class="form-group mb-0">
            <label>eBay Client Secret</label>
            <input v-model.trim="secretsForm.ebay_client_secret" type="password" autocomplete="new-password" placeholder="Leave empty to keep current value" />
            <label class="clear-check"><input v-model="secretsForm.clear_ebay_client_secret" type="checkbox" /> Clear stored value</label>
          </div>
          <div class="form-group mb-0">
            <label>RAWG API Key</label>
            <input v-model.trim="secretsForm.rawg_api_key" type="password" autocomplete="new-password" placeholder="Leave empty to keep current value" />
            <label class="clear-check"><input v-model="secretsForm.clear_rawg_api_key" type="checkbox" /> Clear stored value</label>
          </div>
          <div class="form-group mb-0">
            <label>OpenCritic (RapidAPI key)</label>
            <input v-model.trim="secretsForm.opencritic_api_key" type="password" autocomplete="new-password" placeholder="Leave empty to keep current value" />
            <label class="clear-check"><input v-model="secretsForm.clear_opencritic_api_key" type="checkbox" /> Clear stored value</label>
          </div>
          <div class="form-group mb-0">
            <label>PriceCharting Token</label>
            <input v-model.trim="secretsForm.pricecharting_token" type="password" autocomplete="new-password" placeholder="Leave empty to keep current value" />
            <label class="clear-check"><input v-model="secretsForm.clear_pricecharting_token" type="checkbox" /> Clear stored value</label>
          </div>
        </div>
        <div class="secret-actions mt-2">
          <button @click="saveSecrets" class="btn btn-primary" :disabled="secretsSaving">
            {{ secretsSaving ? 'Saving…' : 'Save Credentials' }}
          </button>
        </div>
      </section>

      <section v-if="section === 'maintenance'" class="card settings-section">
        <div class="info-grid mb-2">
          <div class="info-item">
            <label>Price Update Scheduler</label>
            <span :class="schedulerEnabled ? 'status-ok' : 'status-warn'">
              {{ schedulerEnabled ? `Active (${info.scheduler_cron})` : 'Disabled' }}
            </span>
          </div>
          <div class="info-item">
            <label>Bulk Enrich</label>
            <span>{{ formatTimestamp(info.last_bulk_enrich_at) }}</span>
          </div>
          <div class="info-item">
            <label>Bulk Price Update</label>
            <span>{{ formatTimestamp(info.last_bulk_price_update_at) }}</span>
          </div>
          <div class="info-item">
            <label>Catalog Scrape</label>
            <span>{{ formatTimestamp(info.last_catalog_scrape_at) }}</span>
          </div>
        </div>

        <div class="settings-columns">
          <div class="subpanel">
            <h3>Automated Price Updates</h3>
            <p class="text-muted mb-2">Automatically refresh market prices on a schedule.</p>
            <div class="flex gap-2 items-center wrap-mobile">
              <select class="limit-input" v-model="schedulerInterval" style="width: auto;">
                <option :value="0">Off (manual only)</option>
                <option :value="2">Every 2 hours</option>
                <option :value="6">Every 6 hours</option>
                <option :value="12">Every 12 hours</option>
                <option :value="24">Every 24 hours</option>
                <option :value="168">Weekly</option>
              </select>
              <button @click="saveScheduler" class="btn btn-secondary" :disabled="schedulerSaving">
                {{ schedulerSaving ? 'Saving…' : 'Save Schedule' }}
              </button>
            </div>
          </div>

          <div class="subpanel">
            <h3>Bulk Cover Enrichment</h3>
            <p class="text-muted mb-2">Fetch missing covers from metadata providers.</p>
            <div class="flex gap-2 items-center mb-2 wrap-mobile">
              <label class="text-muted">Limit per run:</label>
              <input v-model.number="enrichLimit" type="number" min="1" max="500" class="limit-input" />
            </div>
            <button @click="runBulkEnrich" class="btn btn-primary" :disabled="enriching">
              {{ enriching ? `Enriching… (${enrichProgress.success + enrichProgress.failed}/${enrichProgress.total})` : 'Run Bulk Enrich' }}
            </button>
            <div v-if="enrichDone" class="result-box mt-2">
              {{ enrichProgress.success }} covers fetched, {{ enrichProgress.failed }} failed, {{ enrichProgress.total }} processed.
            </div>
          </div>

          <div class="subpanel">
            <h3>Bulk Price Update</h3>
            <p class="text-muted mb-2">Refresh market values across the library.</p>
            <div class="flex gap-2 items-center mb-2 wrap-mobile">
              <label class="text-muted">Limit per run:</label>
              <input v-model.number="priceLimit" type="number" min="1" max="500" class="limit-input" />
            </div>
            <button @click="runBulkPriceUpdate" class="btn btn-primary" :disabled="priceUpdating">
              {{ priceUpdating ? `Updating… (${priceProgress.done}/${priceProgress.total})` : 'Run Bulk Price Update' }}
            </button>
            <div v-if="priceUpdateDone" class="result-box mt-2">
              {{ priceProgress.success }} updated, {{ priceProgress.failed }} not found, {{ priceProgress.total }} total.
            </div>
          </div>
        </div>
      </section>

      <template v-if="section === 'backup'">
      <!-- Popcornhour's Settings -> Backup: automatic backups on the server, Back up now, and the saved list. -->
      <section class="card settings-section">
        <div class="backup-rows">
          <div class="backup-row">
            <span class="backup-row-copy">
              <span class="backup-row-title">Backup folder</span>
              <span class="backup-row-hint backup-folder">{{ backupState?.folder ?? '…' }}</span>
            </span>
          </div>

          <label class="glass-toggle backup-row">
            <span>
              <span class="glass-toggle-title">Automatic backup</span>
              <span class="glass-toggle-hint">Save a backup to this folder on a schedule</span>
            </span>
            <input
              type="checkbox"
              role="switch"
              :checked="backupSettings?.auto ?? true"
              :disabled="!backupSettings || backupSaving"
              @change="updateBackupSettings({ auto: $event.target.checked })"
            />
          </label>

          <button
            type="button"
            class="backup-row backup-row-button"
            :disabled="!backupSettings?.auto || backupSaving"
            @click="updateBackupSettings({ frequency: backupSettings?.frequency === 'daily' ? 'weekly' : 'daily' })"
          >
            <span class="backup-row-copy">
              <span class="backup-row-title">Backup frequency</span>
              <span class="backup-row-hint">Keeps the last 7, then one a week for 4 weeks</span>
            </span>
            <span class="backup-frequency">{{ backupSettings?.frequency === 'weekly' ? 'Weekly' : 'Daily' }}</span>
          </button>

          <button type="button" class="backup-row backup-row-button" :disabled="backingUp" @click="backupNow">
            <span class="backup-row-icon" aria-hidden="true">
              <svg v-if="backingUp" class="spin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a9 9 0 1 1-6.219-8.56" /></svg>
              <svg v-else viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M15.2 3a2 2 0 0 1 1.4.6l3.8 3.8a2 2 0 0 1 .6 1.4V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z" /><path d="M17 21v-7a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v7" /><path d="M7 3v4a1 1 0 0 0 1 1h7" /></svg>
            </span>
            <span class="backup-row-copy">
              <span class="backup-row-title">Back up now</span>
              <span class="backup-row-hint">{{ lastBackup ? `Last backup: ${backupWhen(lastBackup.created_at)} · ${backupSize(lastBackup.size)}` : 'No backups yet' }}</span>
            </span>
          </button>

          <button type="button" class="backup-row backup-row-button" @click="browsingBackups = true">
            <span class="backup-row-icon" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z" /></svg>
            </span>
            <span class="backup-row-copy">
              <span class="backup-row-title">Browse backups</span>
              <span class="backup-row-hint">View, restore, download or delete saved backups ({{ backupList.length }})</span>
            </span>
          </button>
        </div>
        <p class="text-muted backup-small">
          A backup is also saved before every import, before the database is cleared and before a restore.
          It holds the whole database, including the provider keys, but not uploaded images (the uploads folder).
        </p>
      </section>

      <section class="card settings-section">
        <div class="section-header">
          <div>
            <p class="section-kicker">Data</p>
            <h2>Import &amp; Export</h2>
          </div>
        </div>

        <div class="backup-note">
          <strong>Backup reminder:</strong> the backups above and the CSV export hold your collection data, but a full server backup also needs the uploaded images (the uploads folder).
        </div>

        <div class="settings-columns">
          <div class="subpanel">
            <h3>Import</h3>
            <p class="text-muted mb-2">
              A CSV (this app's export, CLZ Games' or any with a Title column) or a My Game Collection backup.
              The format is recognised automatically; items you already have are skipped.
            </p>
            <div class="flex gap-2 items-center import-row">
              <input type="file" @change="onImportFile" />
              <button class="btn btn-primary" @click="importCollection" :disabled="!importFile || importLoading">
                {{ importLoading ? 'Importing…' : 'Import' }}
              </button>
            </div>
            <div v-if="importResult" class="mt-2">
              <p v-if="importResult.format" class="text-muted">Read as: {{ importResult.format }}</p>
              <p v-if="importResult.imported != null" class="text-success">{{ importResult.imported }} imported</p>
              <p v-if="importResult.skipped_duplicates" class="text-muted">{{ importResult.skipped_duplicates }} already in your collection, skipped</p>
              <p v-for="err in importResult.errors" :key="err" class="text-error">{{ err }}</p>
            </div>
          </div>

          <div class="subpanel">
            <h3>Collection Export</h3>
            <p class="text-muted mb-2">Download the current collection as CSV.</p>
            <button @click="exportCSV" class="btn btn-secondary">Download CSV Export</button>
          </div>
        </div>
      </section>

      <!-- Browse backups: the saved list, each with Download, Restore and Delete (Restore and Delete ask first). -->
      <div v-if="browsingBackups" class="modal-backdrop" @click.self="closeBackupList">
        <div class="modal backup-modal" role="dialog" aria-modal="true" aria-labelledby="backup-list-title">
          <div class="backup-modal-head">
            <h2 id="backup-list-title">Backups</h2>
            <button type="button" class="backup-icon-btn" aria-label="Close" title="Close" @click="closeBackupList">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18" /><path d="m6 6 12 12" /></svg>
            </button>
          </div>
          <p v-if="!backupList.length" class="text-muted">No backups yet.</p>
          <ul v-else class="backup-list">
            <li v-for="b in backupList" :key="b.name" class="backup-item">
              <div class="backup-item-row">
                <div class="backup-item-copy">
                  <div class="backup-row-title">{{ backupWhen(b.created_at).replace(' at ', ', ') }}</div>
                  <div class="backup-row-hint">{{ BACKUP_KIND_LABEL[b.kind] || b.kind }} · {{ backupSize(b.size) }}</div>
                </div>
                <button type="button" class="backup-icon-btn" aria-label="Download" title="Download" :disabled="backupBusy" @click="downloadBackup(b.name)">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V3" /><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><path d="m7 10 5 5 5-5" /></svg>
                </button>
                <button type="button" class="backup-icon-btn" aria-label="Restore" title="Restore" :disabled="backupBusy" @click="backupConfirm = { name: b.name, action: 'restore' }">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8" /><path d="M3 3v5h5" /></svg>
                </button>
                <button type="button" class="backup-icon-btn" aria-label="Delete" title="Delete" :disabled="backupBusy" @click="backupConfirm = { name: b.name, action: 'delete' }">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18" /><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6" /><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2" /></svg>
                </button>
              </div>
              <div v-if="backupConfirm?.name === b.name" class="backup-confirm">
                <p class="backup-row-hint">
                  {{ backupConfirm.action === 'restore'
                    ? 'Replace your collection with this backup? Your collection as it is now is saved as a backup first, so you can undo this.'
                    : 'Delete this backup? This cannot be undone.' }}
                </p>
                <div class="backup-confirm-actions">
                  <button
                    type="button"
                    class="btn btn-small"
                    :class="backupConfirm.action === 'restore' ? 'btn-primary' : 'btn-danger'"
                    :disabled="backupBusy"
                    @click="backupConfirm.action === 'restore' ? restoreBackup(b.name) : deleteBackup(b.name)"
                  >
                    {{ backupBusy ? (backupConfirm.action === 'restore' ? 'Restoring…' : 'Deleting…') : (backupConfirm.action === 'restore' ? 'Restore' : 'Delete') }}
                  </button>
                  <button type="button" class="btn btn-secondary btn-small" :disabled="backupBusy" @click="backupConfirm = null">Cancel</button>
                </div>
              </div>
            </li>
          </ul>
        </div>
      </div>
      </template>

      <section v-if="section === 'reset'" class="card settings-section danger-card">
        <div class="settings-columns danger-columns">
          <div class="subpanel subpanel-danger">
            <h3>Clear Cover Links</h3>
            <p class="text-muted mb-2">Remove all saved cover URLs so the library can be enriched again from scratch.</p>
            <button @click="clearCovers" class="btn btn-danger" :disabled="clearing">
              {{ clearing ? 'Clearing…' : 'Clear All Covers' }}
            </button>
            <div v-if="clearDone" class="result-box mt-2">All covers cleared. You can run Bulk Enrich again now.</div>
          </div>

          <div class="subpanel subpanel-danger">
            <h3>Clear Database</h3>
            <p class="text-muted mb-2">Delete all games from the database. Use this only for test environments. A backup is saved first (Settings → Backup).</p>
            <button @click="clearDatabase" class="btn btn-danger" :disabled="clearLoading">
              {{ clearLoading ? 'Clearing…' : 'Clear Database' }}
            </button>
            <div v-if="clearResult" class="result-box mt-2">{{ clearResult.message }}</div>
          </div>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { backupsApi, importApi, priceApi, settingsApi } from '../api'
import { getAdminApiKey, setAdminApiKey } from '../api/http'
import { notifyError, notifySuccess } from '../composables/useNotifications'
import { ACCENTS, DETAIL_SECTIONS, THEMES, loadUiPrefs, setUiPrefs } from '../utils/uiPreferences'
import { settingsSection } from '../utils/settingsSections'

const props = defineProps({ section: { type: String, required: true } })
const router = useRouter()
/** The page being shown (Appearance, Backup, ...); an unknown one goes back to the Settings menu. */
const current = computed(() => settingsSection(props.section))
watch(current, (value) => { if (!value) router.replace('/more') }, { immediate: true })

/** Back goes back in history when there is somewhere to go (so the phone's Back gesture and this agree), otherwise
 *  (the page was opened directly) it opens the Settings menu. */
function goBack() {
  if (window.history.state?.back) router.back()
  else router.push('/more')
}

// ── Backup (as Popcornhour's Settings -> Backup) ──
const BACKUP_KIND_LABEL = {
  manual: 'Manual',
  auto: 'Automatic',
  'before-restore': 'Before a restore',
  'before-import': 'Before an import',
  'before-clear': 'Before clearing the database',
}
const backupState = ref(null)
const backupSaving = ref(false)
const backingUp = ref(false)
const backupBusy = ref(false)
const browsingBackups = ref(false)
const backupConfirm = ref(null)
const backupSettings = computed(() => backupState.value?.settings ?? null)
const backupList = computed(() => backupState.value?.backups ?? [])
const lastBackup = computed(() => backupList.value[0] ?? null)

function errorText(res, fallback) {
  const detail = res?.data?.detail
  return detail?.message || (typeof detail === 'string' ? detail : '') || fallback
}

function backupWhen(iso) {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return String(iso)
  const date = d.toLocaleDateString('en-AU', { day: 'numeric', month: 'short', year: 'numeric' })
  const time = d.toLocaleTimeString('en-AU', { hour: '2-digit', minute: '2-digit', hour12: false })
  return `${date} at ${time}`
}

function backupSize(bytes) {
  return bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.max(1, Math.round(bytes / 1024))} KB`
}

async function loadBackups() {
  try {
    const res = await backupsApi.state()
    if (res.ok) backupState.value = res.data
    else notifyError(errorText(res, 'Could not load backups.'))
  } catch {
    notifyError('Could not load backups.')
  }
}

async function updateBackupSettings(change) {
  backupSaving.value = true
  try {
    const res = await backupsApi.updateSettings(change)
    if (res.ok) backupState.value = res.data
    else notifyError(errorText(res, 'Could not save the backup settings.'))
  } catch {
    notifyError('Could not save the backup settings.')
  } finally {
    backupSaving.value = false
  }
}

async function backupNow() {
  backingUp.value = true
  try {
    const res = await backupsApi.backupNow()
    if (res.ok) notifySuccess('Backup saved.')
    else notifyError(`Backup failed: ${errorText(res, 'unknown error')}`)
    await loadBackups()
  } catch {
    notifyError('Backup failed.')
  } finally {
    backingUp.value = false
  }
}

function closeBackupList() {
  if (backupBusy.value) return
  browsingBackups.value = false
  backupConfirm.value = null
}

async function downloadBackup(name) {
  try {
    const res = await backupsApi.download(name)
    if (!res.ok) notifyError(errorText(res, 'Could not download that backup.'))
  } catch {
    notifyError('Could not download that backup.')
  }
}

async function restoreBackup(name) {
  backupBusy.value = true
  try {
    const res = await backupsApi.restore(name)
    if (!res.ok) {
      notifyError(`Restore failed: ${errorText(res, 'unknown error')}`)
      return
    }
    notifySuccess('Backup restored. Your previous collection was saved first.')
    // Every page now shows the restored data: start the app afresh.
    setTimeout(() => location.reload(), 1200)
  } catch {
    notifyError('Restore failed.')
  } finally {
    backupBusy.value = false
  }
}

async function deleteBackup(name) {
  backupBusy.value = true
  try {
    const res = await backupsApi.remove(name)
    if (res.ok) backupConfirm.value = null
    else notifyError(errorText(res, 'Could not delete that backup.'))
    await loadBackups()
  } catch {
    notifyError('Could not delete that backup.')
  } finally {
    backupBusy.value = false
  }
}

watch(() => props.section, (section) => { if (section === 'backup') loadBackups() }, { immediate: true })

const info = ref({})
const infoLoading = ref(false)
const enriching = ref(false)
const enrichDone = ref(false)
const enrichLimit = ref(500)
const enrichProgress = ref({ success: 0, failed: 0, total: 0 })
const clearing = ref(false)
const clearDone = ref(false)
const importFile = ref(null)
const importLoading = ref(false)
const importResult = ref(null)
const clearLoading = ref(false)
const clearResult = ref(null)
const priceUpdating = ref(false)
const priceUpdateDone = ref(false)
const priceLimit = ref(100)
const priceProgress = ref({ success: 0, failed: 0, total: 0, done: 0 })
const schedulerInterval = ref(0)
const schedulerSaving = ref(false)
const uiPrefs = ref(loadUiPrefs())
const localAdminKey = ref(getAdminApiKey())
const secretsSaving = ref(false)
const secretsForm = ref({
  igdb_client_id: '',
  igdb_client_secret: '',
  ebay_client_id: '',
  ebay_client_secret: '',
  rawg_api_key: '',
  opencritic_api_key: '',
  pricecharting_token: '',
  clear_igdb_client_id: false,
  clear_igdb_client_secret: false,
  clear_ebay_client_id: false,
  clear_ebay_client_secret: false,
  clear_rawg_api_key: false,
  clear_opencritic_api_key: false,
  clear_pricecharting_token: false,
})

const coverCoverage = computed(() => Number(info.value.cover_coverage_pct || 0))
const providersConfigured = computed(() => Number(info.value.providers_configured || 0))
const providersTotal = computed(() => Number(info.value.providers_total || 5))
const schedulerEnabled = computed(() => Boolean(info.value.scheduler_enabled))
const setupHints = computed(() => {
  const hints = []
  if (!info.value.igdb_configured) hints.push('Set IGDB credentials to improve metadata and cover lookup.')
  if (!info.value.ebay_configured) hints.push('Add eBay credentials to enable reliable market prices.')
  if ((info.value.missing_covers ?? 0) > 0) hints.push('Run Bulk Enrich to reduce missing covers.')
  if ((info.value.remote_covers ?? 0) > 0) hints.push('Some covers still use remote URLs; re-enrich to cache more locally.')
  return hints
})
/** Change one appearance setting: it applies straight away and is remembered on this device. */
function setPref(change) {
  uiPrefs.value = setUiPrefs({ ...uiPrefs.value, ...change })
}

function onDetailSectionChange(key, event) {
  const detailSections = { ...uiPrefs.value.detailSections, [key]: !!event?.target?.checked }
  uiPrefs.value = setUiPrefs({ ...uiPrefs.value, detailSections })
}

function saveLocalAdminKey() {
  setAdminApiKey(localAdminKey.value)
  notifySuccess('Local admin key saved for this browser.')
}

function clearLocalAdminKey() {
  localAdminKey.value = ''
  setAdminApiKey('')
  notifySuccess('Local admin key removed from this browser.')
}

function resetSecretsForm() {
  secretsForm.value = {
    igdb_client_id: '',
    igdb_client_secret: '',
    ebay_client_id: '',
    ebay_client_secret: '',
    rawg_api_key: '',
    opencritic_api_key: '',
    pricecharting_token: '',
    clear_igdb_client_id: false,
    clear_igdb_client_secret: false,
    clear_ebay_client_id: false,
    clear_ebay_client_secret: false,
    clear_rawg_api_key: false,
    clear_opencritic_api_key: false,
    clear_pricecharting_token: false,
  }
}

async function saveSecrets() {
  const payload = { clear: [] }
  const fields = ['igdb_client_id', 'igdb_client_secret', 'ebay_client_id', 'ebay_client_secret', 'rawg_api_key', 'opencritic_api_key', 'pricecharting_token']
  let changed = false

  for (const field of fields) {
    const value = String(secretsForm.value[field] || '').trim()
    const clearFlag = Boolean(secretsForm.value[`clear_${field}`])
    if (value) {
      payload[field] = value
      changed = true
      continue
    }
    if (clearFlag) {
      payload.clear.push(field)
      changed = true
    }
  }

  if (!changed) {
    notifyError('No credential changes to save.')
    return
  }

  secretsSaving.value = true
  try {
    const res = await settingsApi.updateSecrets(payload)
    if (!res.ok) {
      const detail = res.data?.detail
      notifyError(detail?.message || detail || 'Failed to save credentials.')
      return
    }
    notifySuccess('Credentials saved server-side.')
    resetSecretsForm()
    await loadInfo()
  } catch (e) {
    console.error('Save credentials failed:', e)
    notifyError('Failed to save credentials.')
  } finally {
    secretsSaving.value = false
  }
}

async function saveScheduler() {
  schedulerSaving.value = true
  try {
    const res = await settingsApi.updateScheduler({ interval: schedulerInterval.value })
    if (res.ok) {
      notifySuccess('Scheduler updated.')
      await loadInfo()
    } else {
      const detail = res.data?.detail
      notifyError(detail?.message || detail || 'Failed to update scheduler.')
    }
  } catch (e) {
    console.error('Update scheduler failed:', e)
    notifyError('Failed to update scheduler.')
  } finally {
    schedulerSaving.value = false
  }
}

function formatTimestamp(value) {
  if (!value) return 'Never'
  try {
    const raw = String(value)
    const normalized = raw.includes('T') ? raw : `${raw.replace(' ', 'T')}Z`
    const dt = new Date(normalized)
    if (Number.isNaN(dt.getTime())) return raw
    return dt.toLocaleString()
  } catch {
    return String(value)
  }
}

function onImportFile(e) {
  importFile.value = e.target.files[0]
  importResult.value = null
}

async function importCollection() {
  if (!importFile.value) return
  importLoading.value = true
  importResult.value = null
  const formData = new FormData()
  formData.append('file', importFile.value)
  try {
    const res = await importApi.file(formData)
    if (res.ok) {
      importResult.value = res.data
      notifySuccess(`Import finished (${res.data?.imported ?? 0} imported).`)
    } else {
      const detail = res.data?.detail
      const message = detail?.message || detail || 'Import failed.'
      importResult.value = { errors: [message] }
      notifyError(message)
    }
  } catch (e) {
    importResult.value = { errors: ['Import failed'] }
    notifyError('Import failed.')
  } finally {
    importLoading.value = false
    loadBackups() // the import saved a backup first
  }
}

async function loadInfo() {
  infoLoading.value = true
  try {
    const res = await settingsApi.info()
    if (res.ok) {
      info.value = res.data
      schedulerInterval.value = res.data.scheduler_interval || 0
    } else {
      const detail = res.data?.detail
      notifyError(detail?.message || detail || 'Failed to load settings.')
    }
  } catch (e) {
    console.error('Failed to load settings:', e)
    notifyError('Failed to load settings.')
  } finally {
    infoLoading.value = false
  }
}

async function runBulkEnrich() {
  enriching.value = true
  enrichDone.value = false
  enrichProgress.value = { success: 0, failed: 0, total: 0 }
  try {
    const res = await settingsApi.bulkEnrich(enrichLimit.value)
    if (res.ok) {
      enrichProgress.value = res.data
      enrichDone.value = true
      notifySuccess(`Bulk enrich finished (${res.data?.success ?? 0} success).`)
      await loadInfo()
    } else {
      const detail = res.data?.detail
      notifyError(detail?.message || detail || 'Bulk enrich failed.')
    }
  } catch (e) {
    console.error('Bulk enrich failed:', e)
    notifyError('Bulk enrich failed.')
  } finally {
    enriching.value = false
  }
}

async function runBulkPriceUpdate() {
  priceUpdating.value = true
  priceUpdateDone.value = false
  priceProgress.value = { success: 0, failed: 0, total: 0, done: 0 }
  try {
    const res = await priceApi.bulk(priceLimit.value)
    if (res.ok) {
      const data = res.data
      priceProgress.value = { ...data, done: data.total }
      priceUpdateDone.value = true
      notifySuccess(`Bulk price update finished (${data?.success ?? 0} updated).`)
    } else {
      const detail = res.data?.detail
      notifyError(detail?.message || detail || 'Bulk price update failed.')
    }
  } catch (e) {
    console.error('Bulk price update failed:', e)
    notifyError('Bulk price update failed.')
  } finally {
    priceUpdating.value = false
  }
}

async function exportCSV() {
  try {
    const res = await importApi.exportCsv()
    if (res.ok) notifySuccess(`Export downloaded (${res.data?.filename || 'pixelated_export.csv'}).`)
    else {
      const detail = res.data?.detail
      notifyError(detail?.message || detail || 'Export failed.')
    }
  } catch (e) {
    notifyError('Export failed.')
  }
}

async function clearCovers() {
  if (!confirm('Are you sure? This will remove all cover URLs from your collection.')) return
  clearing.value = true
  clearDone.value = false
  try {
    const res = await settingsApi.clearCovers()
    if (res.ok) {
      clearDone.value = true
      notifySuccess('All covers cleared.')
      await loadInfo()
    } else {
      const detail = res.data?.detail
      notifyError(detail?.message || detail || 'Failed to clear covers.')
    }
  } catch (e) {
    console.error('Clear covers failed:', e)
    notifyError('Failed to clear covers.')
  } finally {
    clearing.value = false
  }
}

async function clearDatabase() {
  if (!confirm('Really delete the entire collection database? This cannot be undone.')) return
  clearLoading.value = true
  try {
    const res = await settingsApi.clearDatabase()
    clearResult.value = res.data
    if (res.ok) notifySuccess('Database cleared.')
    else {
      const detail = res.data?.detail
      notifyError(detail?.message || detail || 'Failed to clear database.')
    }
    location.reload()
  } catch (e) {
    clearResult.value = { message: `Error: ${e.message}` }
    notifyError('Failed to clear database.')
  } finally {
    clearLoading.value = false
  }
}

onMounted(loadInfo)
</script>

<style scoped>
.settings-header {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  align-items: flex-start;
  flex-wrap: wrap;
}

.settings-stack {
  display: grid;
  gap: 1rem;
}

.settings-section {
  display: grid;
  gap: 1rem;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
}

.section-header h2 {
  margin: 0;
  font-size: 1.15rem;
}

.section-kicker {
  margin: 0 0 0.2rem;
  font-size: 0.72rem;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-muted);
}

.mb-0 { margin-bottom: 0; }
.mt-2 { margin-top: 1rem; }
.wrap-mobile { flex-wrap: wrap; }

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 0.75rem;
}

.kpi-card {
  background: rgba(0, 0, 0, 0.2);
  border: 1px solid var(--glass-border);
  border-radius: 0.75rem;
  padding: 0.75rem;
}

.kpi-card label {
  display: block;
  font-size: 0.72rem;
  color: var(--text-muted);
  margin-bottom: 0.2rem;
}

.kpi-value {
  font-size: 1.2rem;
  font-weight: 700;
}

.kpi-sub {
  margin-top: 0.2rem;
  font-size: 0.75rem;
  color: var(--text-muted);
}

.coverage-track {
  margin-top: 0.35rem;
  width: 100%;
  height: 6px;
  background: #1e293b;
  border-radius: 999px;
  overflow: hidden;
}

.coverage-fill {
  height: 100%;
  background: linear-gradient(90deg, #34d399, #22c55e);
}

.setup-hints {
  background: rgba(59, 130, 246, 0.08);
  border: 1px solid rgba(59, 130, 246, 0.25);
  border-radius: 0.75rem;
  padding: 0.85rem;
}

.hint-title {
  font-size: 0.82rem;
  font-weight: 600;
  margin-bottom: 0.35rem;
}

.hint-list {
  margin: 0;
  padding-left: 1.15rem;
  display: grid;
  gap: 0.15rem;
  color: var(--text-muted);
  font-size: 0.82rem;
}

.appearance-grid,
.secrets-grid,
.info-grid,
.run-grid,
.settings-columns {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.85rem;
}

/* ── Appearance, as Popcornhour's ── */
.appearance-hint {
  margin-top: 0.15rem;
  font-size: 0.85rem;
}

.appearance-label {
  font-size: 0.9rem;
  font-weight: 600;
}

/* Theme: two cards side by side, each a tiny picture of the theme over its name and hint. */
.theme-cards {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
  margin-top: 0.5rem;
}

.theme-card {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  min-height: 0;
  padding: 0.5rem;
  border-radius: 0.75rem;
  border: 2px solid var(--glass-border);
  background: none;
  color: var(--text);
  font: inherit;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.15s ease;
}

.theme-card.active {
  border-color: var(--primary);
}

@media (hover: hover) {
  .theme-card:not(.active):hover {
    border-color: rgba(255, 255, 255, 0.4);
  }
}

.theme-card-pic {
  position: relative;
  display: block;
  height: 3.5rem;
  margin-bottom: 0.35rem;
  overflow: hidden;
  border-radius: 0.5rem;
  box-shadow: 0 0 0 1px rgba(255, 255, 255, 0.1);
}

.theme-card-bar {
  position: absolute;
  top: 0.5rem;
  left: 0.5rem;
  right: 0.5rem;
  height: 1.25rem;
  border-radius: 0.375rem;
}

.theme-card-pill {
  position: absolute;
  bottom: 0.5rem;
  left: 0.5rem;
  width: 3rem;
  height: 0.875rem;
  border: 1px solid;
  border-radius: 999px;
}

.theme-card-tick {
  position: absolute;
  right: 0.375rem;
  bottom: 0.375rem;
  display: grid;
  place-items: center;
  width: 1.25rem;
  height: 1.25rem;
  border-radius: 999px;
  background: var(--primary);
  color: #fff;
}

.theme-card-tick svg {
  width: 0.875rem;
  height: 0.875rem;
}

.theme-card-name {
  padding: 0 0.25rem;
  font-size: 0.9rem;
  font-weight: 600;
}

.theme-card-hint {
  padding: 0 0.25rem 0.15rem;
  font-size: 0.78rem;
  line-height: 1.35;
  color: var(--text-muted);
}

/* Accent colour: a row of round swatches, the chosen one ringed and ticked. */
.accent-dots {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin-top: 0.75rem;
}

.accent-dot {
  display: grid;
  place-items: center;
  width: 2.75rem;
  height: 2.75rem;
  min-height: 0;
  padding: 0;
  border-radius: 999px;
  border: 2px solid transparent;
  color: rgba(0, 0, 0, 0.8);
  cursor: pointer;
  transition: transform 0.15s ease, border-color 0.15s ease;
}

.accent-dot.active {
  border-color: var(--text);
  transform: scale(1.05);
}

@media (hover: hover) {
  .accent-dot:not(.active):hover {
    border-color: rgba(255, 255, 255, 0.4);
  }
}

.accent-dot svg {
  width: 1.25rem;
  height: 1.25rem;
}

.detail-section-checks {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1.5rem;
  margin-top: 0.5rem;
}

.detail-section-check {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  font-size: 0.9rem;
  cursor: pointer;
}

/* Liquid glass: a labelled on/off switch. */
.glass-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  cursor: pointer;
}

.glass-toggle-title {
  display: block;
  font-size: 0.9rem;
  font-weight: 600;
}

.glass-toggle-hint {
  display: block;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.glass-toggle input {
  appearance: none;
  -webkit-appearance: none;
  flex-shrink: 0;
  position: relative;
  width: 2.75rem;
  height: 1.5rem;
  min-height: 0;
  padding: 0;
  border-radius: 999px;
  background: var(--bg-lighter);
  border: 1px solid var(--glass-border-hover);
  cursor: pointer;
  transition: background-color 0.2s ease;
}

.glass-toggle input::after {
  content: '';
  position: absolute;
  top: 2px;
  left: 2px;
  width: calc(1.5rem - 6px);
  height: calc(1.5rem - 6px);
  border-radius: 999px;
  background: #fff;
  transition: transform 0.2s ease;
}

.glass-toggle input:checked {
  background: var(--primary);
  border-color: transparent;
}

.glass-toggle input:checked::after {
  transform: translateX(1.25rem);
}

.glass-toggle input:focus-visible {
  outline: 2px solid var(--primary);
  outline-offset: 2px;
}

.clear-check {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-top: 0.25rem;
}

.secret-actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.info-item,
.subpanel {
  background: rgba(0, 0, 0, 0.2);
  padding: 1rem;
  border-radius: 0.75rem;
  border: 1px solid var(--glass-border);
}

.info-item label {
  display: block;
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-bottom: 0.25rem;
}

.subpanel h3 {
  margin: 0 0 0.35rem;
  font-size: 1rem;
}

.backup-note {
  background: rgba(245, 158, 11, 0.08);
  border: 1px solid rgba(245, 158, 11, 0.25);
  border-radius: 0.75rem;
  padding: 0.85rem 1rem;
  color: #fcd34d;
}

/* ── Page header: the "Settings" back link over the title ── */
.settings-page {
  max-width: 60rem;
}

.settings-header h1 {
  margin: 0.5rem 0 0;
}

.settings-header p {
  margin: 0.25rem 0 0;
  font-size: 0.9rem;
}

.settings-back {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  min-height: 0;
  margin-left: -0.5rem;
  padding: 0.25rem 0.5rem;
  border: none;
  border-radius: 999px;
  background: none;
  color: var(--text-muted);
  font: inherit;
  font-size: 0.875rem;
  cursor: pointer;
}

.settings-back:hover {
  color: var(--text);
}

.settings-back svg {
  width: 1rem;
  height: 1rem;
}

/* ── Backup, as Popcornhour's: a box of rows divided by thin lines ── */
.backup-rows {
  display: flex;
  flex-direction: column;
  padding: 0 1rem;
  border: 1px solid var(--glass-border);
  border-radius: 0.75rem;
}

.backup-row {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.8rem 0;
}

.backup-row + .backup-row {
  border-top: 1px solid var(--glass-border);
}

.backup-row-button {
  width: 100%;
  min-height: 0;
  border: none;
  border-radius: 0;
  background: none;
  color: var(--text);
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.backup-row-button:disabled {
  opacity: 0.5;
  cursor: default;
}

.backup-row-copy {
  flex: 1;
  min-width: 0;
}

.backup-row-title {
  display: block;
  font-size: 0.9rem;
  font-weight: 600;
}

.backup-row-hint {
  display: block;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.backup-folder {
  word-break: break-all;
}

.backup-row-icon {
  flex-shrink: 0;
  color: var(--text-muted);
}

.backup-row-icon svg {
  display: block;
  width: 1.25rem;
  height: 1.25rem;
}

.backup-frequency {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--primary);
}

.backup-small {
  margin: 0;
  font-size: 0.8rem;
}

.spin {
  animation: spin 0.9s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* Browse backups: a pop-up with the saved list. */
.modal-backdrop {
  position: fixed;
  inset: 0;
  z-index: 200;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
  background: rgba(0, 0, 0, 0.5);
}

.modal {
  width: 100%;
  max-width: 32rem;
  padding: 1.25rem;
  border: 1px solid var(--glass-border);
  border-radius: 1rem;
  background: var(--menu-bg);
  box-shadow: var(--glass-shadow);
}

.backup-modal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.75rem;
}

.backup-modal-head h2 {
  margin: 0;
  font-size: 1.15rem;
}

.backup-list {
  display: grid;
  gap: 0.5rem;
  max-height: 60vh;
  margin: 0 -0.5rem 0 0;
  padding: 0 0.5rem 0 0;
  overflow-y: auto;
  list-style: none;
}

.backup-item {
  padding: 0.75rem 0.85rem;
  border-radius: 1rem;
  background: rgba(255, 255, 255, 0.07);
}

.backup-item-row {
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.backup-item-copy {
  flex: 1;
  min-width: 0;
}

.backup-icon-btn {
  display: grid;
  place-items: center;
  flex-shrink: 0;
  width: 2.25rem;
  height: 2.25rem;
  min-height: 0;
  padding: 0;
  border: none;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.07);
  color: var(--text);
  cursor: pointer;
}

.backup-icon-btn:hover:not(:disabled) {
  background: rgba(255, 255, 255, 0.13);
}

.backup-icon-btn:disabled {
  opacity: 0.5;
  cursor: default;
}

.backup-icon-btn svg {
  width: 1rem;
  height: 1rem;
}

.backup-confirm {
  margin-top: 0.75rem;
  padding-top: 0.75rem;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.backup-confirm-actions {
  display: flex;
  gap: 0.5rem;
  margin-top: 0.5rem;
}

.status-ok { color: var(--success); font-weight: 700; }
.status-error { color: var(--error); font-weight: 700; }
.status-warn { color: var(--warning); font-weight: 700; }

.limit-input {
  width: 80px;
  padding: 0.4rem;
  border-radius: 0.4rem;
  border: 1px solid var(--border);
  background: var(--bg);
  color: var(--text);
}

.result-box {
  background: var(--bg);
  padding: 0.75rem 1rem;
  border-radius: 0.5rem;
  font-size: 0.9rem;
  color: var(--success);
}

.danger-card {
  border: 1px solid rgba(239, 68, 68, 0.3);
}

.subpanel-danger {
  border-color: rgba(239, 68, 68, 0.2);
}

@media (max-width: 639px) {
  .settings-header,
  .section-header {
    flex-direction: column;
    align-items: stretch;
  }

  .limit-input {
    width: 100%;
  }

  .import-row {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
