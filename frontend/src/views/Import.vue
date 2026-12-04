<template>
  <div class="container">
    <h1 class="mb-3">Import Collection</h1>

    <!-- One import for every format: the server works out which one the file is. -->
    <div class="card">
      <h3>Import a collection</h3>
      <p class="text-muted mb-2">
        Choose any of these and it is recognised automatically:
      </p>
      <ul class="format-list text-muted mb-2">
        <li><strong>CSV</strong>: this app's export, CLZ Games' export, or any spreadsheet with a Title column (Platform, Barcode, Purchase Price, Value, Notes and the rest are read when they're there)</li>
        <li><strong>My Game Collection backup</strong> (Android): the backup file as the app saves it, often named like <code>20261203_161938.c</code></li>
      </ul>
      <p class="text-muted mb-2">
        Items you already have (same title on the same platform) are skipped, so importing a file twice is safe. A backup is saved first, and covers are downloaded in the background afterwards.
      </p>

      <input type="file" @change="handleFile" class="mb-2" />

      <button @click="importFile" class="btn btn-primary" :disabled="!file || importing">
        {{ importing ? 'Importing...' : 'Import' }}
      </button>

      <div v-if="result" class="result mt-2">
        <p v-if="result.format" class="text-muted">Read as: {{ result.format }}</p>
        <p v-if="result.imported > 0" class="text-success">
          ✅ Imported {{ result.imported }} item{{ result.imported === 1 ? '' : 's' }}
        </p>
        <p v-if="result.skipped_duplicates > 0" class="text-muted">
          ⏩ {{ result.skipped_duplicates }} already in your collection, skipped
        </p>
        <div v-if="result.errors?.length" class="error-block">
          <p class="text-error">⚠️ {{ result.errors.length }} could not be imported:</p>
          <ul class="error-list">
            <li v-for="err in result.errors" :key="err">{{ err }}</li>
          </ul>
        </div>
        <p v-if="result.error" class="text-error">❌ {{ result.error }}</p>
      </div>
    </div>

    <!-- Export -->
    <div class="card mt-3">
      <h3>Export Collection</h3>
      <p class="text-muted mb-2">Download your collection as CSV</p>
      <button @click="exportCsv" class="btn btn-secondary">
        Download CSV
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { importApi } from '../api'
import { notifyError, notifySuccess } from '../composables/useNotifications'

const file = ref(null)
const importing = ref(false)
const result = ref(null)

function handleFile(e) {
  file.value = e.target.files[0]
  result.value = null
}

async function importFile() {
  if (!file.value) return

  importing.value = true
  const formData = new FormData()
  formData.append('file', file.value)

  try {
    const res = await importApi.file(formData)
    if (res.ok) {
      result.value = res.data
      notifySuccess(`Import finished (${res.data?.imported ?? 0} imported).`)
    } else {
      const detail = res.data?.detail
      const message = detail?.message || detail || 'Import failed.'
      result.value = { error: message }
      notifyError(message)
    }
  } catch (e) {
    console.error('Import failed:', e)
    result.value = { error: 'Import failed' }
    notifyError('Import failed.')
  } finally {
    importing.value = false
  }
}

async function exportCsv() {
  try {
    const res = await importApi.exportCsv()
    if (res.ok) notifySuccess(`Export downloaded (${res.data?.filename || 'pixelated_export.csv'}).`)
    else {
      const detail = res.data?.detail
      notifyError(detail?.message || detail || 'Export failed.')
    }
  } catch (e) {
    console.error('Export failed:', e)
    notifyError('Export failed.')
  }
}
</script>

<style scoped>
.result {
  background: var(--bg);
  padding: 1rem;
  border-radius: 0.5rem;
}

.format-list {
  margin: 0 0 0.5rem 1.25rem;
}

.error-block {
  margin-top: 0.5rem;
}

.error-list {
  margin: 0.25rem 0 0 1.25rem;
  font-size: 0.85rem;
  color: var(--error, #ef4444);
}
</style>
