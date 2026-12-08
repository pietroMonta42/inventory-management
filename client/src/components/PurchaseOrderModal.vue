<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">{{ mode === 'create' ? 'Create Purchase Order' : 'View Purchase Order' }}</h3>
            <button class="close-button" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path d="M15 5L5 15M5 5L15 15" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <!-- Create Mode -->
            <div v-if="mode === 'create'">
              <div class="backlog-info">
                <h4 class="item-name">{{ backlogItem.item_name }}</h4>
                <div class="item-sku">SKU: {{ backlogItem.item_sku }}</div>
                <div class="shortage-info">
                  Shortage: {{ backlogItem.quantity_needed - backlogItem.quantity_available }} units
                </div>
              </div>

              <form @submit.prevent="submitPO" class="po-form">
                <div class="form-group">
                  <label for="supplier_name" class="form-label">Supplier Name <span class="required">*</span></label>
                  <input
                    id="supplier_name"
                    v-model="formData.supplier_name"
                    type="text"
                    class="form-input"
                    required
                    placeholder="Enter supplier name"
                  />
                </div>

                <div class="form-group">
                  <label for="quantity" class="form-label">Quantity <span class="required">*</span></label>
                  <input
                    id="quantity"
                    v-model.number="formData.quantity"
                    type="number"
                    class="form-input"
                    min="1"
                    required
                    placeholder="Enter quantity"
                  />
                  <div class="form-hint">
                    Suggested: {{ backlogItem.quantity_needed - backlogItem.quantity_available }} units
                  </div>
                </div>

                <div class="form-group">
                  <label for="unit_cost" class="form-label">Unit Cost <span class="required">*</span></label>
                  <input
                    id="unit_cost"
                    v-model.number="formData.unit_cost"
                    type="number"
                    class="form-input"
                    min="0"
                    step="0.01"
                    required
                    placeholder="Enter unit cost"
                  />
                </div>

                <div class="form-group">
                  <label for="expected_delivery_date" class="form-label">Expected Delivery Date <span class="required">*</span></label>
                  <input
                    id="expected_delivery_date"
                    v-model="formData.expected_delivery_date"
                    type="date"
                    class="form-input"
                    required
                  />
                </div>

                <div class="form-group">
                  <label for="notes" class="form-label">Notes</label>
                  <textarea
                    id="notes"
                    v-model="formData.notes"
                    class="form-textarea"
                    rows="3"
                    placeholder="Optional notes"
                  ></textarea>
                </div>

                <div v-if="submitError" class="error-message">
                  {{ submitError }}
                </div>

                <div class="total-display">
                  <span class="total-label">Total Cost:</span>
                  <span class="total-value">${{ totalCost.toFixed(2) }}</span>
                </div>
              </form>
            </div>

            <!-- View Mode -->
            <div v-else-if="mode === 'view'">
              <div v-if="loadingPO" class="loading">Loading purchase order...</div>
              <div v-else-if="poError" class="error-message">{{ poError }}</div>
              <div v-else-if="purchaseOrder" class="po-details">
                <div class="backlog-info">
                  <h4 class="item-name">{{ backlogItem.item_name }}</h4>
                  <div class="item-sku">SKU: {{ backlogItem.item_sku }}</div>
                </div>

                <div class="info-grid">
                  <div class="info-item">
                    <div class="info-label">PO ID</div>
                    <div class="info-value">{{ purchaseOrder.id }}</div>
                  </div>

                  <div class="info-item">
                    <div class="info-label">Supplier</div>
                    <div class="info-value">{{ purchaseOrder.supplier_name }}</div>
                  </div>

                  <div class="info-item">
                    <div class="info-label">Quantity</div>
                    <div class="info-value">{{ purchaseOrder.quantity }} units</div>
                  </div>

                  <div class="info-item">
                    <div class="info-label">Unit Cost</div>
                    <div class="info-value">${{ purchaseOrder.unit_cost.toFixed(2) }}</div>
                  </div>

                  <div class="info-item">
                    <div class="info-label">Total Cost</div>
                    <div class="info-value total-highlight">${{ (purchaseOrder.quantity * purchaseOrder.unit_cost).toFixed(2) }}</div>
                  </div>

                  <div class="info-item">
                    <div class="info-label">Expected Delivery</div>
                    <div class="info-value">{{ formatDate(purchaseOrder.expected_delivery_date) }}</div>
                  </div>

                  <div class="info-item">
                    <div class="info-label">Status</div>
                    <div class="info-value">
                      <span class="badge">{{ purchaseOrder.status }}</span>
                    </div>
                  </div>

                  <div class="info-item">
                    <div class="info-label">Created Date</div>
                    <div class="info-value">{{ formatDate(purchaseOrder.created_date) }}</div>
                  </div>

                  <div v-if="purchaseOrder.notes" class="info-item full-width">
                    <div class="info-label">Notes</div>
                    <div class="info-value">{{ purchaseOrder.notes }}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="modal-footer">
            <button class="btn-secondary" @click="close">{{ mode === 'create' ? 'Cancel' : 'Close' }}</button>
            <button
              v-if="mode === 'create'"
              type="submit"
              class="btn-primary"
              :disabled="!isFormValid || submitting"
              @click="submitPO"
            >
              {{ submitting ? 'Creating...' : 'Create Purchase Order' }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { api } from '../api'

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false
  },
  backlogItem: {
    type: Object,
    default: null
  },
  mode: {
    type: String,
    default: 'create',
    validator: (value) => ['create', 'view'].includes(value)
  }
})

const emit = defineEmits(['close', 'po-created'])

// Create mode state
const formData = ref({
  supplier_name: '',
  quantity: 0,
  unit_cost: 0,
  expected_delivery_date: '',
  notes: ''
})

const submitting = ref(false)
const submitError = ref(null)

// View mode state
const loadingPO = ref(false)
const poError = ref(null)
const purchaseOrder = ref(null)

const totalCost = computed(() => {
  return (formData.value.quantity || 0) * (formData.value.unit_cost || 0)
})

const isFormValid = computed(() => {
  return formData.value.supplier_name.trim() !== '' &&
         formData.value.quantity > 0 &&
         formData.value.unit_cost >= 0 &&
         formData.value.expected_delivery_date !== ''
})

const close = () => {
  emit('close')
}

const submitPO = async () => {
  if (!isFormValid.value || submitting.value) return

  submitting.value = true
  submitError.value = null

  try {
    const poData = {
      backlog_item_id: props.backlogItem.id,
      supplier_name: formData.value.supplier_name,
      quantity: formData.value.quantity,
      unit_cost: formData.value.unit_cost,
      expected_delivery_date: formData.value.expected_delivery_date,
      notes: formData.value.notes
    }

    const response = await api.createPurchaseOrder(poData)
    emit('po-created', response)
    resetForm()
  } catch (err) {
    submitError.value = err.response?.data?.detail || 'Failed to create purchase order'
  } finally {
    submitting.value = false
  }
}

const loadPurchaseOrder = async () => {
  if (props.mode !== 'view' || !props.backlogItem) return

  loadingPO.value = true
  poError.value = null
  purchaseOrder.value = null

  try {
    const response = await api.getPurchaseOrderByBacklogItem(props.backlogItem.id)
    purchaseOrder.value = response
  } catch (err) {
    if (err.response?.status === 404) {
      poError.value = 'No purchase order found for this backlog item'
    } else {
      poError.value = 'Failed to load purchase order'
    }
  } finally {
    loadingPO.value = false
  }
}

const resetForm = () => {
  formData.value = {
    supplier_name: '',
    quantity: 0,
    unit_cost: 0,
    expected_delivery_date: '',
    notes: ''
  }
  submitError.value = null
}

const formatDate = (dateString) => {
  if (!dateString) return 'N/A'
  const date = new Date(dateString)
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric'
  })
}

// Watch for modal opening
watch(() => props.isOpen, (isOpen) => {
  if (isOpen && props.backlogItem) {
    if (props.mode === 'create') {
      // Set default quantity to shortage amount
      formData.value.quantity = props.backlogItem.quantity_needed - props.backlogItem.quantity_available
    } else if (props.mode === 'view') {
      loadPurchaseOrder()
    }
  } else {
    resetForm()
    purchaseOrder.value = null
    poError.value = null
  }
})
</script>

<style scoped>
.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: var(--color-overlay);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: var(--space-4);
}

.modal-container {
  background: var(--color-surface);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-raised);
  max-width: 600px;
  width: 100%;
  max-height: 90vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-6);
  border-bottom: 1px solid var(--color-border);
}

.modal-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--color-text);
  letter-spacing: -0.025em;
}

.close-button {
  background: none;
  border: none;
  color: var(--color-text-muted);
  cursor: pointer;
  padding: var(--space-2);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm);
  transition: all 0.15s ease;
}

.close-button:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-8);
}

.backlog-info {
  padding-bottom: var(--space-6);
  border-bottom: 1px solid var(--color-border);
  margin-bottom: var(--space-6);
}

.item-name {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--color-text);
  margin: 0 0 var(--space-2) 0;
}

.item-sku {
  font-size: 0.875rem;
  color: var(--color-text-muted);
  font-family: 'Monaco', 'Courier New', monospace;
  margin-bottom: var(--space-2);
}

.shortage-info {
  font-size: 0.875rem;
  color: var(--color-warning);
  font-weight: 600;
}

.po-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.form-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--color-text);
}

.required {
  color: var(--color-danger);
}

.form-input,
.form-textarea {
  padding: var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: 0.938rem;
  font-family: inherit;
  color: var(--color-text);
  background: var(--color-surface);
  transition: border-color 0.15s ease;
}

.form-input:focus,
.form-textarea:focus {
  outline: none;
  border-color: var(--color-accent);
}

.form-textarea {
  resize: vertical;
}

.form-hint {
  font-size: 0.813rem;
  color: var(--color-text-muted);
}

.error-message {
  padding: var(--space-3);
  background: var(--color-danger-bg);
  color: var(--color-danger);
  border-radius: var(--radius-md);
  font-size: 0.875rem;
}

.total-display {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--space-4);
  background: var(--color-bg);
  border-radius: var(--radius-md);
  border: 2px solid var(--color-border);
}

.total-label {
  font-size: 1rem;
  font-weight: 600;
  color: var(--color-text);
}

.total-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--color-accent);
}

.loading {
  text-align: center;
  padding: var(--space-6);
  color: var(--color-text-muted);
}

.po-details {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--space-6);
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.info-item.full-width {
  grid-column: 1 / -1;
}

.info-label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-text-muted);
}

.info-value {
  font-size: 0.938rem;
  color: var(--color-text);
  font-weight: 500;
}

.info-value.total-highlight {
  font-size: 1.125rem;
  font-weight: 700;
  color: var(--color-accent);
}

.modal-footer {
  padding: var(--space-6);
  border-top: 1px solid var(--color-border);
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
}

.btn-secondary {
  padding: var(--space-2) var(--space-4);
  background: var(--color-surface-muted);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-weight: 500;
  font-size: 0.875rem;
  color: var(--color-text-body);
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary:hover {
  background: var(--color-border);
  border-color: var(--color-border-strong);
}

.btn-primary {
  padding: var(--space-2) var(--space-4);
  background: var(--color-accent);
  border: 1px solid var(--color-accent);
  border-radius: var(--radius-md);
  font-weight: 500;
  font-size: 0.875rem;
  color: var(--color-surface);
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-primary:hover:not(:disabled) {
  background: var(--color-accent-dark);
  border-color: var(--color-accent-dark);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-sm);
  font-size: 0.813rem;
  font-weight: 600;
  background: var(--color-info-bg);
  color: var(--color-info-text);
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.2s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform 0.2s ease;
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}

.po-button {
  padding: var(--space-2) var(--space-3);
  border: none;
  border-radius: var(--radius-sm);
  font-size: 0.813rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.po-button.create {
  background: var(--color-accent);
  color: var(--color-surface);
}

.po-button.create:hover {
  background: var(--color-accent-dark);
}

.po-button.view {
  background: var(--color-surface-muted);
  color: var(--color-text);
  border: 1px solid var(--color-border);
}

.po-button.view:hover {
  background: var(--color-border);
}
</style>
