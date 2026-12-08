<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budget') }}: {{ money(budget) }}</h3>
        </div>
        <input
          v-model.number="budget"
          class="budget-slider"
          type="range"
          min="0"
          :max="maxBudget"
          :step="step"
          :disabled="maxBudget === 0"
          :aria-label="t('restocking.budget')"
        />
        <div class="budget-hint">{{ t('restocking.budgetHint', { max: money(maxBudget) }) }}</div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.summary.spent') }}</div>
          <div class="stat-value">{{ moneyExact(totalSpent) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.summary.remaining') }}</div>
          <div class="stat-value">{{ moneyExact(remaining) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.summary.longestLeadTime') }}</div>
          <div class="stat-value">{{ t('restocking.summary.days', { count: longestLeadTime }) }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ recommendations.length }})</h3>
          <button class="place-order-btn" :disabled="recommendations.length === 0 || submitting || alreadyPlaced" @click="placeOrder">
            {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="successMessage" class="message success-message" role="status">{{ successMessage }}</div>
        <div v-if="submitError" class="message error-message" role="alert">{{ submitError }}</div>

        <div v-if="recommendations.length === 0" class="empty">
          {{ increasingItems.length === 0 ? t('restocking.noIncreasing') : t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.name') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineCost') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="rec in recommendations" :key="rec.sku">
                <td><strong>{{ rec.sku }}</strong></td>
                <td>{{ rec.name }}</td>
                <td>{{ rec.quantity }}</td>
                <td>{{ moneyExact(rec.unit_cost) }}</td>
                <td><strong>{{ moneyExact(rec.lineCost) }}</strong></td>
                <td>{{ rec.leadTime }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency, currentLocale } = useI18n()

// Mirrors the backend category -> lead time (days) mapping so the UI can show
// lead times before an order exists. Keep in sync with the server values.
const LEAD_TIME_DAYS = {
  'Circuit Boards': 7,
  'Sensors': 10,
  'Controllers': 14,
  'Power Supplies': 17,
  'Actuators': 21
}
const DEFAULT_LEAD_TIME = 14
const leadTimeFor = (category) => LEAD_TIME_DAYS[category] ?? DEFAULT_LEAD_TIME

const loading = ref(true)
const error = ref(null)
const forecasts = ref([])
const budget = ref(0)
const submitting = ref(false)
const submitError = ref(null)
const successMessage = ref(null)

const money = (amount) => formatCurrency(amount, currentCurrency.value)
// Unit and line costs need cents: whole-dollar rounding made $9.90 show as $10
const moneyExact = (amount) => formatCurrencyWithDecimals(amount, currentCurrency.value, 2)

// Items with rising demand and a positive gap, biggest gap first.
const increasingItems = computed(() =>
  forecasts.value
    .filter(f => f.trend === 'increasing' && f.forecasted_demand - f.current_demand > 0)
    .map(f => ({ ...f, gap: f.forecasted_demand - f.current_demand }))
    .sort((a, b) => b.gap - a.gap)
)

const maxBudget = computed(() =>
  Math.ceil(increasingItems.value.reduce((sum, i) => sum + i.gap * i.unit_cost, 0) / step.value) * step.value
)

const step = computed(() => {
  const raw = increasingItems.value.reduce((sum, i) => sum + i.gap * i.unit_cost, 0)
  if (raw >= 100000) return 1000
  if (raw >= 10000) return 100
  if (raw >= 1000) return 10
  return 1
})

// Greedy selection: walk items by largest gap first and buy the whole gap if
// the line fits in the remaining budget; otherwise skip it and keep going so
// cheaper items further down can still be bought.
const recommendations = computed(() => {
  let left = Number(budget.value) || 0
  const picked = []
  for (const item of increasingItems.value) {
    const lineCost = item.gap * item.unit_cost
    if (lineCost <= left) {
      left -= lineCost
      picked.push({
        sku: item.item_sku,
        name: item.item_name,
        category: item.category,
        quantity: item.gap,
        unit_cost: item.unit_cost,
        lineCost,
        leadTime: leadTimeFor(item.category)
      })
    }
  }
  return picked
})

// Fingerprint of the current recommendation (sku:quantity). After an order is
// placed we remember it so the same order can't be submitted twice by accident;
// changing the budget changes the fingerprint and re-enables the button.
const orderSignature = computed(() => recommendations.value.map(r => `${r.sku}:${r.quantity}`).join('|'))
const placedSignature = ref(null)
const alreadyPlaced = computed(() => placedSignature.value !== null && placedSignature.value === orderSignature.value)

const totalSpent = computed(() => recommendations.value.reduce((s, r) => s + r.lineCost, 0))
const remaining = computed(() => (Number(budget.value) || 0) - totalSpent.value)
const longestLeadTime = computed(() => Math.max(0, ...recommendations.value.map(r => r.leadTime)))

const formatDate = (value) => {
  const d = new Date(value)
  if (!value || isNaN(d.getTime())) return value || ''
  return d.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
    year: 'numeric', month: 'short', day: 'numeric'
  })
}

const loadData = async () => {
  try {
    loading.value = true
    error.value = null
    forecasts.value = await api.getDemandForecasts()
    budget.value = maxBudget.value
  } catch (err) {
    error.value = t('restocking.loadFailed') + ': ' + err.message
  } finally {
    loading.value = false
  }
}

const placeOrder = async () => {
  if (recommendations.value.length === 0 || submitting.value || alreadyPlaced.value) return
  const signature = orderSignature.value
  submitting.value = true
  submitError.value = null
  successMessage.value = null
  try {
    const order = await api.createRestockOrder({
      items: recommendations.value.map(r => ({
        sku: r.sku,
        name: r.name,
        category: r.category,
        quantity: r.quantity,
        unit_cost: r.unit_cost
      })),
      budget: Number(budget.value)
    })
    placedSignature.value = signature
    successMessage.value = t('restocking.success', {
      orderNumber: order.order_number,
      date: formatDate(order.expected_delivery)
    })
  } catch (err) {
    // FastAPI returns a string detail for our 400s but an array for 422 validation errors
    const detail = err.response?.data?.detail
    submitError.value = typeof detail === 'string' ? detail : t('restocking.failed')
  } finally {
    submitting.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.budget-card {
  margin-bottom: var(--space-6);
}

.budget-slider {
  width: 100%;
  accent-color: var(--color-accent);
  margin: var(--space-2) 0;
}

.budget-hint {
  font-size: 0.813rem;
  color: var(--color-text-muted);
}

.place-order-btn {
  background: var(--color-accent);
  color: var(--color-surface);
  border: none;
  border-radius: var(--radius-sm);
  padding: var(--space-2) var(--space-4);
  font-weight: 600;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: var(--color-accent);
}

.place-order-btn:disabled {
  background: var(--color-border);
  color: var(--color-text-muted);
  cursor: not-allowed;
}

.message {
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-sm);
  margin-bottom: var(--space-4);
  font-size: 0.875rem;
}

.success-message {
  background: var(--color-success-bg);
  color: var(--color-success-text);
  border: 1px solid var(--color-success);
}

.error-message {
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
  border: 1px solid var(--color-danger-bg);
}

.empty {
  padding: var(--space-6);
  text-align: center;
  color: var(--color-text-muted);
}
</style>
