/**
 * The app's own settings, one page each (/settings/<id>), as Popcornhour's Settings menu: each is a row in the
 * Settings menu (views/MoreMenu.vue) that opens its page (views/Settings.vue).
 */
export const SETTINGS_SECTIONS = [
  { id: 'appearance', icon: '🎨', title: 'Appearance', hint: 'Theme, colour and what the detail page shows' },
  { id: 'providers', icon: '🔑', title: 'Providers & keys', hint: 'IGDB, eBay, RAWG, OpenCritic and PriceCharting' },
  { id: 'maintenance', icon: '🛠️', title: 'Maintenance', hint: 'Price schedule, bulk covers and prices' },
  { id: 'backup', icon: '💾', title: 'Backup', hint: 'Copies of your collection saved on your server, CLZ import, CSV export' },
  { id: 'overview', icon: '📊', title: 'System overview', hint: 'Version, item counts and storage' },
  { id: 'reset', icon: '⚠️', title: 'Reset & cleanup', hint: 'Clear cover links or the whole database' },
]

export function settingsSection(id) {
  return SETTINGS_SECTIONS.find(s => s.id === id) || null
}
