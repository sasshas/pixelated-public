<template>
  <div class="container">
    <h1 class="mb-3">Collection Statistics</h1>

    <div v-if="loading" class="loading">Loading stats...</div>

    <div v-else>
      <!-- KPI Cards -->
      <div class="stats-grid mb-3">
        <div class="card stat-card">
          <h3>Total Items</h3>
          <p class="stat-value">{{ stats.total_games }}</p>
        </div>
        <div class="card stat-card">
          <h3>Collection Value</h3>
          <p class="stat-value text-success">{{ money(stats.total_value) }}</p>
        </div>
        <div class="card stat-card">
          <h3>Invested</h3>
          <p class="stat-value">{{ money(stats.purchase_value) }}</p>
        </div>
        <div class="card stat-card">
          <h3>Profit/Loss</h3>
          <p class="stat-value" :class="stats.profit_loss >= 0 ? 'text-success' : 'text-error'">
            {{ signedMoney(stats.profit_loss) }}
          </p>
        </div>
        <div class="card stat-card">
          <h3>Wishlist</h3>
          <p class="stat-value">{{ stats.wishlist_count }} items</p>
        </div>
      </div>

      <!-- Charts Row -->
      <div class="charts-row mb-4">
        <!-- Donut: By Platform (Count) -->
        <div class="card chart-card premium-glass">
          <h3 class="mb-3 flex items-center gap-2">
            <span class="icon">📊</span> Items by Platform
          </h3>
          <div class="chart-container">
            <Doughnut v-if="platformChartData" :data="platformChartData" :options="donutOptions" />
          </div>
        </div>

        <!-- Donut: By Platform (Value) -->
        <div class="card chart-card premium-glass">
          <h3 class="mb-3 flex items-center gap-2">
            <span class="icon">💰</span> Value by Platform
          </h3>
          <div class="chart-container">
            <Doughnut v-if="platformValueChartData" :data="platformValueChartData" :options="donutOptions" />
          </div>
        </div>
      </div>

      <div class="charts-row mb-4">
        <!-- Donut: By Condition -->
        <div class="card chart-card premium-glass">
          <h3 class="mb-3 flex items-center gap-2">
            <span class="icon">✨</span> By Condition
          </h3>
          <div class="chart-container">
            <Doughnut v-if="conditionChartData" :data="conditionChartData" :options="donutOptions" />
          </div>
        </div>

        <!-- Bar: Value by Type -->
        <div class="card chart-card premium-glass">
          <h3 class="mb-3 flex items-center gap-2">
            <span class="icon">🏷️</span> Value by Type
          </h3>
          <div class="chart-container">
            <Bar v-if="typeChartData" :data="typeChartData" :options="barOptions" />
          </div>
        </div>
      </div>

      <!-- Top Widgets Row -->
      <div class="top-widgets-row mb-4" v-if="stats.top_valuable?.length || stats.top_gainers?.length">
        <div class="card widget-card premium-glass" v-if="stats.top_valuable?.length">
          <div class="flex flex-between items-center mb-4">
            <h3 class="m-0 flex items-center gap-2">
              <span class="icon">🏆</span> Most Valuable Items
            </h3>
            <button class="btn btn-sm btn-ghost" @click="showAllValuable = !showAllValuable" v-if="stats.top_valuable.length > 5">
              {{ showAllValuable ? 'Show Less' : 'Show All' }}
            </button>
          </div>
          <div class="widget-list">
            <router-link :to="`/game/${item.id}`" class="widget-item premium-hover" v-for="item in visibleValuable" :key="item.id">
              <div class="widget-img-wrapper">
                <img :src="item.cover_url || '/placeholder.png'" class="widget-img" alt="Cover" />
              </div>
              <div class="widget-info">
                <span class="widget-title">{{ item.title }}</span>
                <span class="widget-value text-gradient-success">{{ money(item.current_value) }}</span>
              </div>
            </router-link>
          </div>
        </div>

        <div class="card widget-card premium-glass" v-if="stats.top_gainers?.length">
          <div class="flex flex-between items-center mb-4">
            <h3 class="m-0 flex items-center gap-2">
              <span class="icon">📈</span> Top Gainers
            </h3>
            <button class="btn btn-sm btn-ghost" @click="showAllGainers = !showAllGainers" v-if="stats.top_gainers.length > 5">
              {{ showAllGainers ? 'Show Less' : 'Show All' }}
            </button>
          </div>
          <div class="widget-list">
            <router-link :to="`/game/${item.id}`" class="widget-item premium-hover" v-for="item in visibleGainers" :key="item.id">
              <div class="widget-img-wrapper">
                <img :src="item.cover_url || '/placeholder.png'" class="widget-img" alt="Cover" />
              </div>
              <div class="widget-info">
                <span class="widget-title">{{ item.title }}</span>
                <span class="widget-value" :class="item.profit_loss >= 0 ? 'text-gradient-success' : 'text-error'">
                   {{ signedMoney(item.profit_loss) }}
                </span>
              </div>
            </router-link>
          </div>
        </div>
      </div>

      <!-- Historical Value Chart -->
      <div class="card chart-card mb-4 history-card premium-glass">
        <div class="history-head">
          <div>
            <h3 class="m-0 flex items-center gap-2">
              <span class="icon">📅</span> Value History
            </h3>
            <div v-if="historySummary" class="history-summary">
              <span class="history-total">{{ money(historySummary.last) }}</span>
              <span
                class="history-change"
                :class="historySummary.change > 0 ? 'up' : historySummary.change < 0 ? 'down' : ''"
              >
                {{ historySummary.change > 0 ? '↑' : historySummary.change < 0 ? '↓' : '→' }}
                {{ money(Math.abs(historySummary.change)) }}
                <template v-if="historySummary.pct != null">({{ historySummary.pct >= 0 ? '+' : '−' }}{{ Math.abs(historySummary.pct).toFixed(1) }}%)</template>
              </span>
              <span class="history-since">since {{ formatLongDate(historySummary.firstDate) }}</span>
            </div>
          </div>
          <div class="range-tabs" role="tablist" aria-label="History range">
            <button
              v-for="opt in HISTORY_RANGES"
              :key="opt.days"
              type="button"
              role="tab"
              class="range-tab"
              :class="{ active: historyDays === opt.days }"
              :aria-selected="historyDays === opt.days"
              @click="setHistoryRange(opt.days)"
            >{{ opt.label }}</button>
          </div>
        </div>
        <div v-if="historyLoading && !historyPoints.length" class="loading-state">
           <div class="spinner"></div>
           <span>Loading history...</span>
        </div>
        <div v-else-if="!historyChartData" class="empty-state">
          <template v-if="historyPoints.length === 1">
            <strong class="empty-value">{{ money(historyPoints[0].total) }}</strong>
            <span>on {{ formatLongDate(historyPoints[0].t) }}. The trend line appears after the next daily snapshot (03:00).</span>
          </template>
          <span v-else>No value history in this range yet. A snapshot of the collection is taken every day at 03:00.</span>
        </div>
        <div v-else class="history-chart-wrapper" :class="{ refreshing: historyLoading }">
          <Line :data="historyChartData" :options="lineOptions" />
        </div>
      </div>

      <div v-if="stats.lots_summary?.total_lots" class="card chart-card mb-4 premium-glass">
        <div class="flex flex-between items-center mb-4">
          <h3 class="m-0 flex items-center gap-2">
            <span class="icon">📦</span> Lots & Resale
          </h3>
          <router-link to="/lots" class="btn btn-sm btn-secondary">
            Open Lots
          </router-link>
        </div>

        <div class="lot-summary-grid mb-3">
          <div class="lot-summary-card">
            <span class="summary-label">Lots</span>
            <strong>{{ stats.lots_summary.total_lots }}</strong>
            <small>{{ stats.lots_summary.item_count }} items tracked</small>
          </div>
          <div class="lot-summary-card">
            <span class="summary-label">Cost Basis</span>
            <strong>{{ money(stats.lots_summary.total_cost_basis) }}</strong>
            <small>Bundle purchase total</small>
          </div>
          <div class="lot-summary-card">
            <span class="summary-label">Net Sales</span>
            <strong>{{ money(stats.lots_summary.net_sales) }}</strong>
            <small>Recovered from sold items</small>
          </div>
          <div class="lot-summary-card">
            <span class="summary-label">Realized Profit</span>
            <strong :class="stats.lots_summary.realized_profit >= 0 ? 'text-success' : 'text-error'">
              {{ signedMoney(stats.lots_summary.realized_profit) }}
            </strong>
            <small>Closed sales only</small>
          </div>
          <div class="lot-summary-card">
            <span class="summary-label">Remaining Cost</span>
            <strong>{{ money(stats.lots_summary.remaining_cost_basis) }}</strong>
            <small>Still tied to inventory</small>
          </div>
          <div class="lot-summary-card">
            <span class="summary-label">Expected Remaining</span>
            <strong>{{ money(stats.lots_summary.expected_remaining_value) }}</strong>
            <small>
              Gap: {{ money(stats.lots_summary.break_even_gap) }}
            </small>
          </div>
        </div>

        <table v-if="stats.lots_overview?.length" class="stats-table">
          <thead>
            <tr>
              <th>Lot</th>
              <th>Items</th>
              <th>Cost Basis</th>
              <th>Net Sales</th>
              <th>Profit</th>
              <th>Recovery</th>
              <th>Break-even Gap</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="lot in stats.lots_overview.slice(0, 6)" :key="lot.id">
              <td>
                <div class="lot-name-cell">
                  <strong>{{ lot.name }}</strong>
                  <span v-if="lot.purchase_date">{{ lot.purchase_date }}</span>
                </div>
              </td>
              <td>{{ lot.item_count }}</td>
              <td>{{ money(lot.total_cost_basis) }}</td>
              <td>{{ money(lot.net_sales) }}</td>
              <td :class="lot.realized_profit >= 0 ? 'text-success' : 'text-error'">
                {{ signedMoney(lot.realized_profit) }}
              </td>
              <td>{{ formatNumber(lot.recovery_rate_pct) }}%</td>
              <td>{{ money(lot.break_even_gap) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- By Type Table -->
      <div v-if="stats.by_type?.length" class="card mt-3">
        <h3 class="mb-2">By Type</h3>
        <table class="stats-table">
          <thead>
            <tr>
              <th>Type</th>
              <th>Count</th>
              <th>Value</th>
              <th>Invested</th>
              <th>Profit/Loss</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="t in stats.by_type" :key="t.item_type">
              <td>{{ capitalize(t.item_type) }}</td>
              <td>{{ t.count }}</td>
              <td>{{ money(t.value) }}</td>
              <td>{{ money(t.invested) }}</td>
              <td :class="(t.value - t.invested) >= 0 ? 'text-success' : 'text-error'">
                {{ signedMoney(t.value - t.invested) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- By Platform Table -->
      <div v-if="stats.by_platform?.length" class="card mt-3">
        <h3 class="mb-2">By Platform</h3>
        <table class="stats-table">
          <thead>
            <tr>
              <th>Platform</th>
              <th>Items</th>
              <th>Value</th>
              <th>Invested</th>
              <th>Profit/Loss</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="p in stats.by_platform" :key="p.name">
              <td>{{ p.name }}</td>
              <td>{{ p.count }}</td>
              <td>{{ money(p.value) }}</td>
              <td>{{ money(p.invested) }}</td>
              <td :class="(p.profit_loss || 0) >= 0 ? 'text-success' : 'text-error'">
                {{ signedMoney(p.profit_loss || 0) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { statsApi } from '../api'
import { money, signedMoney } from '../utils/money'
import { Doughnut, Bar, Line } from 'vue-chartjs'
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
  CategoryScale,
  LinearScale,
  BarElement,
  LineElement,
  PointElement,
  Title,
  Filler
} from 'chart.js'

ChartJS.register(ArcElement, Tooltip, Legend, CategoryScale, LinearScale, BarElement, LineElement, PointElement, Title, Filler)

const stats = ref({
  total_games: 0,
  total_value: 0,
  purchase_value: 0,
  profit_loss: 0,
  wishlist_count: 0,
  by_platform: [],
  by_type: [],
  by_condition: [],
  top_valuable: [],
  top_gainers: [],
  lots_summary: {
    total_lots: 0,
    item_count: 0,
    total_cost_basis: 0,
    net_sales: 0,
    realized_profit: 0,
    remaining_cost_basis: 0,
    expected_remaining_value: 0,
    break_even_gap: 0
  },
  lots_overview: []
})
const visibleValuable = computed(() => {
  return showAllValuable.value ? stats.value.top_valuable : stats.value.top_valuable.slice(0, 5)
})
const visibleGainers = computed(() => {
  return showAllGainers.value ? stats.value.top_gainers : stats.value.top_gainers.slice(0, 5)
})

const showAllValuable = ref(false)
const showAllGainers = ref(false)
const historyData = ref([])
const historyDays = ref(30)
const historyLoading = ref(false)
const loading = ref(true)

const COLORS = [
  '#6366f1','#22d3ee','#f59e0b','#10b981','#ef4444',
  '#8b5cf6','#ec4899','#14b8a6','#f97316','#84cc16'
]

const platformChartData = computed(() => {
  if (!stats.value.by_platform?.length) return null
  const top = [...stats.value.by_platform].sort((a,b) => b.count - a.count).slice(0, 9)
  return {
    labels: top.map(p => p.name),
    datasets: [{
      data: top.map(p => p.count),
      backgroundColor: COLORS,
      borderWidth: 0,
      hoverOffset: 15
    }]
  }
})

const platformValueChartData = computed(() => {
  if (!stats.value.by_platform?.length) return null
  const top = [...stats.value.by_platform].sort((a,b) => b.value - a.value).slice(0, 9)
  return {
    labels: top.map(p => p.name),
    datasets: [{
      data: top.map(p => p.value),
      backgroundColor: COLORS,
      borderWidth: 0,
      hoverOffset: 15
    }]
  }
})

const conditionChartData = computed(() => {
  if (!stats.value.by_condition?.length) return null
  return {
    labels: stats.value.by_condition.map(c => capitalize(c.condition) || 'Unknown'),
    datasets: [{
      data: stats.value.by_condition.map(c => c.count),
      backgroundColor: ['#10b981', '#f59e0b', '#ef4444', '#6366f1', '#8b5cf6'],
      borderWidth: 0,
      hoverOffset: 15
    }]
  }
})

const typeChartData = computed(() => {
  if (!stats.value.by_type?.length) return null
  return {
    labels: stats.value.by_type.map(t => capitalize(t.item_type)),
    datasets: [
      {
        label: 'Value',
        data: stats.value.by_type.map(t => t.value),
        backgroundColor: '#6366f1'
      },
      {
        label: 'Invested',
        data: stats.value.by_type.map(t => t.invested),
        backgroundColor: '#22d3ee'
      }
    ]
  }
})

const donutOptions = {
  responsive: true,
  plugins: {
    legend: { position: 'right', labels: { color: '#e2e8f0', boxWidth: 12 } }
  }
}

const DAY_MS = 86400000
const HISTORY_RANGES = [
  { days: 30, label: '30D' },
  { days: 90, label: '90D' },
  { days: 365, label: '1Y' },
  { days: 3650, label: 'All' }
]

/** Snapshot dates are calendar days ("YYYY-MM-DD"); x positions are whole days since the epoch. */
function dayNumber(value) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(value || ''))
  if (!m) return null
  return Math.round(Date.UTC(+m[1], +m[2] - 1, +m[3]) / DAY_MS)
}

function todayNumber() {
  const now = new Date()
  return Math.round(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) / DAY_MS)
}

function formatDay(day, withYear = false) {
  const d = new Date(day * DAY_MS)
  const dd = String(d.getUTCDate()).padStart(2, '0')
  const mm = String(d.getUTCMonth() + 1).padStart(2, '0')
  return withYear ? `${dd}.${mm}.${String(d.getUTCFullYear()).slice(-2)}` : `${dd}.${mm}`
}

function formatLongDate(day) {
  if (day == null) return ''
  return new Date(day * DAY_MS).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })
}

/** One point per day, oldest first, limited to the chosen range of calendar days. */
const historyPoints = computed(() => {
  const byDay = new Map()
  for (const h of historyData.value || []) {
    const t = dayNumber(h.date)
    if (t == null) continue
    byDay.set(t, { t, total: Number(h.total) || 0, games: Number(h.games) || 0, hardware: Number(h.hardware) || 0 })
  }
  const from = todayNumber() - historyDays.value + 1
  return [...byDay.values()].filter((p) => p.t >= from).sort((a, b) => a.t - b.t)
})

const historySummary = computed(() => {
  const pts = historyPoints.value
  if (pts.length < 2) return null
  const first = pts[0]
  const last = pts[pts.length - 1]
  const change = last.total - first.total
  return { last: last.total, change, pct: first.total > 0 ? (change / first.total) * 100 : null, firstDate: first.t }
})

const lineOptions = computed(() => {
  const pts = historyPoints.value
  const minX = pts[0]?.t ?? 0
  const maxX = pts[pts.length - 1]?.t ?? 0
  const span = Math.max(1, maxX - minX)
  const withYear = span > 300 || new Date(minX * DAY_MS).getUTCFullYear() !== new Date(maxX * DAY_MS).getUTCFullYear()
  const muted = '#94a3b8'
  const grid = 'rgba(255, 255, 255, 0.06)'
  const step = Math.max(1, Math.ceil(span / 6))
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 400 },
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: {
        position: 'top',
        align: 'end',
        labels: { color: muted, usePointStyle: true, pointStyle: 'circle', boxWidth: 8, boxHeight: 8, font: { size: 12 } }
      },
      tooltip: {
        callbacks: {
          title: (items) => formatLongDate(items[0]?.parsed.x),
          label: (item) => ` ${item.dataset.label}: ${money(item.parsed.y)}`
        }
      }
    },
    scales: {
      x: {
        type: 'linear',
        min: minX,
        max: maxX,
        // Always label the latest day; drop the regular tick just before it when the two would crowd.
        afterBuildTicks: (axis) => {
          axis.ticks = axis.ticks.filter(
            (t) => t.value === maxX || t.value === minX || (maxX - t.value >= step * 0.6 && t.value - minX >= step * 0.6)
          )
        },
        ticks: {
          color: muted,
          maxRotation: 0,
          autoSkipPadding: 16,
          stepSize: step,
          callback: (v) => (Number.isInteger(v) ? formatDay(v, withYear) : '')
        },
        grid: { display: false }
      },
      y: {
        beginAtZero: false,
        grace: '8%',
        ticks: {
          color: muted,
          maxTicksLimit: 6,
          callback: (v) => money(v, { whole: true })
        },
        grid: { color: grid },
        border: { display: false }
      }
    }
  }
})

function formatNumber(num) {
  return num?.toLocaleString('en-AU', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) || '0.00'
}

function capitalize(str) {
  if (!str) return ''
  return str.charAt(0).toUpperCase() + str.slice(1)
}

/** "#8b5cf6" → "rgba(139, 92, 246, a)". Canvas gradients don't understand color-mix(). */
function withAlpha(hex, alpha) {
  const m = /^#?([0-9a-f]{6})$/i.exec(String(hex).trim())
  if (!m) return `rgba(139, 92, 246, ${alpha})`
  const n = parseInt(m[1], 16)
  return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`
}

const historyChartData = computed(() => {
  // The API returns snapshots oldest first; historyPoints keeps that order and spaces them by real date.
  const pts = historyPoints.value
  if (pts.length < 2) return null
  const css = getComputedStyle(document.documentElement)
  const primary = css.getPropertyValue('--primary').trim() || '#8b5cf6'
  // Dots only while there's room for them (fewer points, or a wide chart).
  const dense = (ctx) => (ctx.chart.chartArea?.width || ctx.chart.width) / pts.length < 16
  // Days without a snapshot (the server was off) break the line instead of being bridged by a straight one.
  const series = (key) =>
    pts.flatMap((p, i) => (i > 0 && p.t - pts[i - 1].t > 2 ? [{ x: p.t - 1, y: null }, { x: p.t, y: p[key] }] : [{ x: p.t, y: p[key] }]))
  const thin = (label, key, color) => ({
    label,
    data: series(key),
    borderColor: color,
    backgroundColor: color,
    borderWidth: 1.5,
    tension: 0.25,
    pointRadius: (ctx) => (dense(ctx) ? 0 : 2),
    pointHoverRadius: 4,
    fill: false
  })

  const datasets = [
    {
      label: 'Total',
      data: series('total'),
      borderColor: primary,
      backgroundColor: (ctx) => {
        const area = ctx.chart.chartArea
        if (!area) return 'transparent'
        const g = ctx.chart.ctx.createLinearGradient(0, area.top, 0, area.bottom)
        g.addColorStop(0, withAlpha(primary, 0.35))
        g.addColorStop(1, withAlpha(primary, 0))
        return g
      },
      borderWidth: 2.5,
      tension: 0.25,
      pointRadius: (ctx) => (dense(ctx) ? 0 : 2.5),
      pointHoverRadius: 5,
      pointBackgroundColor: primary,
      fill: 'origin'
    }
  ]
  // The split lines only help when both parts of the collection have value.
  const hasGames = pts.some((p) => p.games > 0)
  const hasHardware = pts.some((p) => p.hardware > 0)
  if (hasGames && hasHardware) {
    datasets.push(thin('Games', 'games', '#60a5fa'), thin('Hardware & other', 'hardware', '#fb923c'))
  }
  return { datasets }
})

function setHistoryRange(days) {
  if (historyDays.value === days) return
  historyDays.value = days
  loadHistory()
}

async function loadHistory() {
  historyLoading.value = true
  try {
    const res = await statsApi.getHistory(historyDays.value)
    historyData.value = res.data || []
  } catch (e) {
    console.error('Failed to load history:', e)
  } finally {
    historyLoading.value = false
  }
}

async function loadStats() {
  try {
    const res = await statsApi.get()
    stats.value = res.data || stats.value
  } catch (e) {
    console.error('Failed to load stats:', e)
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadStats()
  loadHistory()
})
</script>

<style scoped>
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 1.5rem;
}

.stat-card { 
  text-align: center; 
  transition: all 0.4s cubic-bezier(0.34, 1.56, 0.64, 1);
  cursor: default;
  background: linear-gradient(135deg, rgba(30, 30, 50, 0.7), rgba(20, 20, 40, 0.8));
  border: 1px solid rgba(139, 92, 246, 0.2);
  position: relative;
  overflow: hidden;
}

.stat-card::after {
  content: '';
  position: absolute;
  top: -50%;
  left: -50%;
  width: 200%;
  height: 200%;
  background: radial-gradient(circle, rgba(139, 92, 246, 0.1) 0%, transparent 70%);
  opacity: 0;
  transition: opacity 0.4s;
}

.stat-card:hover::after {
  opacity: 1;
}

.stat-card:hover { 
  transform: translateY(-8px) scale(1.02);
  box-shadow: 0 15px 35px rgba(0,0,0,0.4), 0 0 25px rgba(139, 92, 246, 0.2);
  border-color: rgba(139, 92, 246, 0.4);
}

.stat-card h3 { 
  font-size: 0.9rem; 
  color: var(--text-muted); 
  margin-bottom: 0.5rem; 
  text-transform: uppercase; 
  letter-spacing: 1px;
}

.stat-value { 
  font-size: 2.25rem; 
  font-weight: 800; 
  background: linear-gradient(to bottom, #fff, #94a3b8);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.text-success { color: #10b981; }
.text-gradient-success {
  background: linear-gradient(45deg, #10b981, #22d3ee);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}

.charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.5rem;
}

.premium-glass {
  background: rgba(255, 255, 255, 0.03);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(255, 255, 255, 0.08);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
  border-radius: var(--radius-lg);
  transition: all 0.3s ease;
}

.premium-glass:hover {
  background: rgba(255, 255, 255, 0.05);
  border-color: rgba(255, 255, 255, 0.15);
}

.chart-card { padding: 1.8rem; }
.chart-container {
  position: relative;
  height: 280px;
  display: flex;
  justify-content: center;
  align-items: center;
}

.top-widgets-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.5rem;
}

.widget-card { padding: 1.8rem; }
.widget-list { display: flex; flex-direction: column; gap: 1rem; }

.widget-item {
  display: flex;
  align-items: center;
  gap: 1.25rem;
  padding: 0.75rem;
  background: rgba(255,255,255,0.02);
  border-radius: var(--radius-md);
  text-decoration: none;
  color: inherit;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  border: 1px solid transparent;
}

.premium-hover:hover {
  background: rgba(255,255,255,0.06);
  border-color: rgba(139, 92, 246, 0.4);
  transform: translateX(8px);
  box-shadow: -4px 0 15px rgba(139, 92, 246, 0.1);
}

.widget-img-wrapper {
  position: relative;
  flex-shrink: 0;
}

.widget-img { 
  width: 50px; 
  height: 68px; 
  object-fit: cover; 
  border-radius: var(--radius-sm); 
  box-shadow: 0 5px 15px rgba(0,0,0,0.4);
  transition: transform 0.3s;
}

.widget-item:hover .widget-img {
  transform: scale(1.05);
}

.widget-info { display: flex; flex-direction: column; gap: 0.25rem; }
.widget-title { font-weight: 600; font-size: 1rem; }
.widget-value { font-size: 0.9rem; font-weight: 700; }

.history-card { padding: 1.8rem; }
.history-chart-wrapper {
  height: 340px;
  width: 100%;
  transition: opacity 0.2s;
}
.history-chart-wrapper.refreshing { opacity: 0.5; }

.history-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 1rem;
  margin-bottom: 1.25rem;
}

.history-summary {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 0.35rem 0.75rem;
  margin-top: 0.5rem;
}

.history-total {
  font-size: 1.75rem;
  font-weight: 700;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
}

.history-change {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text-muted);
  font-variant-numeric: tabular-nums;
}
.history-change.up { color: #34d399; }
.history-change.down { color: #f87171; }

.history-since {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.range-tabs {
  display: inline-flex;
  padding: 0.2rem;
  gap: 0.15rem;
  border-radius: 0.65rem;
  background: rgba(0, 0, 0, 0.3);
  border: 1px solid var(--glass-border);
}

.range-tab {
  border: none;
  background: transparent;
  color: var(--text-muted);
  font: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  padding: 0.35rem 0.75rem;
  border-radius: 0.5rem;
  cursor: pointer;
  transition: background-color 0.2s, color 0.2s;
}
.range-tab:hover { color: var(--text); }
.range-tab.active {
  background: var(--primary);
  color: #fff;
}

.empty-value {
  font-size: 1.5rem;
  color: var(--text);
}

.empty-state {
  text-align: center;
  padding: 0 1rem;
  max-width: 460px;
  margin: 0 auto;
}

.lot-summary-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 1rem;
}

.lot-summary-card {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  padding: 1rem;
  border-radius: var(--radius-md);
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.06);
}

.lot-summary-card strong {
  font-size: 1.25rem;
}

.summary-label {
  font-size: 0.78rem;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-muted);
}

.lot-summary-card small {
  color: var(--text-muted);
}

.lot-name-cell {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.lot-name-cell span {
  font-size: 0.82rem;
  color: var(--text-muted);
}

.stats-table { width: 100%; border-collapse: separate; border-spacing: 0 0.5rem; }
.stats-table th { 
  padding: 1rem; 
  font-weight: 600; 
  text-transform: uppercase; 
  font-size: 0.75rem; 
  letter-spacing: 1px;
}
.stats-table td { 
  padding: 1rem; 
  background: rgba(255,255,255,0.02);
  border-top: 1px solid rgba(255,255,255,0.05);
  border-bottom: 1px solid rgba(255,255,255,0.05);
}
.stats-table td:first-child { border-left: 1px solid rgba(255,255,255,0.05); border-radius: 8px 0 0 8px; }
.stats-table td:last-child { border-right: 1px solid rgba(255,255,255,0.05); border-radius: 0 8px 8px 0; }

.loading-state, .empty-state {
  height: 350px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  color: var(--text-muted);
}

.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid rgba(139, 92, 246, 0.1);
  border-top-color: var(--primary);
  border-radius: 50%;
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

@media (max-width: 768px) {
  .charts-row, .top-widgets-row { grid-template-columns: 1fr; }
}

@media (max-width: 639px) {
  .history-card { padding: 1.25rem; }
  .history-chart-wrapper { height: 260px; }
  .loading-state, .empty-state { height: 220px; }
  .history-total { font-size: 1.4rem; }
  /* Wide tables scroll inside their card instead of pushing the whole page sideways. */
  .stats-table { display: block; overflow-x: auto; white-space: nowrap; }
  .stats-table th, .stats-table td { padding: 0.65rem 0.75rem; }
}
</style>
