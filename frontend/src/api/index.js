import { apiDelete, apiDownload, apiGet, apiPost, apiPostForm, apiPut } from './http'

export const gamesApi = {
  list: (params = '') => apiGet(`/api/games${params}`),
  get: (id) => apiGet(`/api/games/${id}`),
  create: (payload, force = false) => apiPost(`/api/games${force ? '?force=true' : ''}`, payload),
  update: (id, payload) => apiPut(`/api/games/${id}`, payload),
  remove: (id) => apiDelete(`/api/games/${id}`),
  enrich: (id) => apiPost(`/api/games/${id}/enrich`),
  placeholderCover: (id) => apiPost(`/api/games/${id}/cover-placeholder`),
  findBackdrop: (id) => apiPost(`/api/games/${id}/backdrop`),
  findScores: (id) => apiPost(`/api/games/${id}/scores`),
  findTrailer: (id) => apiPost(`/api/games/${id}/trailer`),
  findTimeToBeat: (id) => apiPost(`/api/games/${id}/time-to-beat`),
  findAgeRating: (id) => apiPost(`/api/games/${id}/age-rating`),
  findOverview: (id) => apiPost(`/api/games/${id}/overview`),
  findPlayModes: (id) => apiPost(`/api/games/${id}/play-modes`),
  /** For the bottom of the item's page, from IGDB: { igdb_id, screenshots: [{ thumb, full }], similar, error }. */
  extras: (id) => apiGet(`/api/games/${id}/extras`),
  /** `slug`: an IGN guide picked from walkthroughOptions, looked up instead of the title. */
  findWalkthrough: (id, slug = '') =>
    apiPost(`/api/games/${id}/walkthrough${slug ? `?slug=${encodeURIComponent(slug)}` : ''}`),
  /** IGN guides that may be the game's: { options: [{ slug, title, url, chapters }], retry }. `q`: another name or an IGN link. */
  walkthroughOptions: (id, q = '') =>
    apiGet(`/api/games/${id}/walkthrough/options${q ? `?q=${encodeURIComponent(q)}` : ''}`),
  uploadCover: (formData) => apiPostForm('/api/upload/cover', formData),
  getImages: (id) => apiGet(`/api/games/${id}/images`),
  uploadImage: (id, payload) => apiPost(`/api/games/${id}/images`, payload),
  deleteImage: (id, imageId) => apiDelete(`/api/games/${id}/images/${imageId}`),
  setPrimaryImage: (id, imageId) => apiPost(`/api/games/${id}/images/${imageId}/primary`)
}

/** The Play Next queue's order (dragged on its page): the queued games' ids, first to play first. */
export const playNextApi = {
  reorder: (ids) => apiPut('/api/play-next', { ids }),
}

export const platformsApi = {
  list: () => apiGet('/api/platforms')
}

export const lookupApi = {
  combined: (title) => apiPost('/api/lookup/combined', { title }),
  rawgDetails: (rawgId) => apiGet(`/api/lookup/rawg/${encodeURIComponent(rawgId)}`),
  /** One IGDB game by id: { result, error }. */
  igdbGame: (igdbId) => apiGet(`/api/lookup/igdb/${encodeURIComponent(igdbId)}`),
  /** GameTDB box scans of a game on a platform: { system, scans: [{ url, region, folder, gametdb_id }], error }. */
  boxScans: (title, platform) =>
    apiGet(`/api/lookup/box-scans?title=${encodeURIComponent(title)}&platform=${encodeURIComponent(platform)}`),
  comicvine: (title) => apiPost('/api/lookup/comicvine', { title }),
  hobbydb: (title) => apiPost('/api/lookup/hobbydb', { title }),
  mfc: (title) => apiPost('/api/lookup/mfc', { title }),
  barcode: (barcode) => apiPost('/api/lookup/barcode', { barcode }),
  consoleFallbacks: () => apiGet('/api/console-fallbacks'),
  /** Every game a company developed or published (IGDB), by each of the company's names. */
  companyGames: (names) => {
    const params = new URLSearchParams()
    for (const name of names) params.append('name', name)
    return apiGet(`/api/companies/games?${params}`)
  }
}

export const trendingApi = {
  /** Home's rows of games from IGDB: { rails: [{ key, title, games }], error }. */
  get: () => apiGet('/api/trending')
}

export const searchApi = {
  /** Games on IGDB matching the words typed: { games: [like trending's], error }. */
  games: (q) => apiGet(`/api/search/games?q=${encodeURIComponent(q)}`)
}

export const igdbGamesApi = {
  /** A game's page for one not in the collection: { game: { title, cover_url, backdrop_url, screenshots, platforms,
   *  trailer_key, time_to_beat, similar, … }, error }. */
  get: (igdbId) => apiGet(`/api/igdb/games/${encodeURIComponent(igdbId)}`)
}

export const importApi = {
  csv: (formData) => apiPostForm('/api/import/csv', formData),
  clz: (formData) => apiPostForm('/api/import/clz', formData),
  exportCsv: () => apiDownload('/api/export/csv', 'pixelated_export.csv')
}

export const statsApi = {
  get: () => apiGet('/api/stats'),
  getHistory: (days) => apiGet(`/api/stats/history${days ? `?days=${days}` : ''}`)
}

export const priceApi = {
  check: (id, source = null) => apiPost(`/api/games/${id}/fetch-market-price${source ? `?source=${source}` : ''}`),
  history: (id) => apiGet(`/api/games/${id}/price-history`),
  manual: (id, payload) => apiPost(`/api/games/${id}/price-manual`, payload),
  deleteHistory: (id, entryId) => apiDelete(`/api/games/${id}/price-history/${entryId}`),
  applyCatalog: (id, catalogId) => apiPost(`/api/games/${id}/price-from-catalog`, { catalog_id: catalogId }),
  bulk: (limit) => apiPost(`/api/prices/update-all?limit=${limit}`)
}

export const settingsApi = {
  info: () => apiGet('/api/settings/info'),
  updateSecrets: (payload) => apiPost('/api/settings/secrets', payload),
  updateScheduler: (payload) => apiPost('/api/settings/scheduler', payload),
  clearCovers: () => apiPost('/api/settings/clear-covers'),
  clearDatabase: () => apiDelete('/api/database/clear'),
  bulkEnrich: (limit) => apiPost(`/api/enrich/all?limit=${limit}`)
}

// Settings -> Backup: copies of the whole database saved on the server.
export const backupsApi = {
  state: () => apiGet('/api/backups'),
  updateSettings: (payload) => apiPost('/api/backups/settings', payload),
  backupNow: () => apiPost('/api/backups'),
  restore: (name) => apiPost(`/api/backups/${encodeURIComponent(name)}/restore`),
  remove: (name) => apiDelete(`/api/backups/${encodeURIComponent(name)}`),
  download: (name) => apiDownload(`/api/backups/${encodeURIComponent(name)}/download`, name)
}

export const priceCatalogApi = {
  search: (params = '') => apiGet(`/api/price-catalog${params}`),
  platforms: () => apiGet('/api/price-catalog/platforms'),
  enrichLibrary: (limit = 120) => apiPost(`/api/price-catalog/enrich-library?limit=${limit}`),
  scrape: (platform = 'all', q = '') => {
    const params = new URLSearchParams()
    if (platform) params.set('platform', platform)
    if (q) params.set('q', q)
    const query = params.toString()
    return apiPost(`/api/price-catalog/scrape${query ? `?${query}` : ''}`)
  },
  clear: (platform = null) => apiDelete(`/api/price-catalog${platform ? `?platform=${encodeURIComponent(platform)}` : ''}`)
}

export const lotsApi = {
  list: () => apiGet('/api/lots'),
  get: (id) => apiGet(`/api/lots/${id}`),
  create: (payload) => apiPost('/api/lots', payload),
  update: (id, payload) => apiPut(`/api/lots/${id}`, payload),
  remove: (id) => apiDelete(`/api/lots/${id}`),
  addItem: (lotId, payload) => apiPost(`/api/lots/${lotId}/items`, payload),
  updateItem: (lotId, itemId, payload) => apiPut(`/api/lots/${lotId}/items/${itemId}`, payload),
  deleteItem: (lotId, itemId) => apiDelete(`/api/lots/${lotId}/items/${itemId}`),
  saveSale: (itemId, payload) => apiPost(`/api/lots/items/${itemId}/sale`, payload),
  deleteSale: (itemId) => apiDelete(`/api/lots/items/${itemId}/sale`)
}
