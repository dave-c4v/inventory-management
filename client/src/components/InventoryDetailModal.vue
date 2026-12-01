<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && inventoryItem" class="modal-overlay" @click="close">
        <div class="modal-container" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">Inventory Item Details</h3>
            <button class="close-button" @click="close">
              <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
                <path
                  d="M15 5L5 15M5 5L15 15"
                  stroke="currentColor"
                  stroke-width="2"
                  stroke-linecap="round"
                />
              </svg>
            </button>
          </div>

          <div class="modal-body">
            <div class="item-header">
              <div class="item-icon" :class="getStockIconClass()">
                <svg width="48" height="48" viewBox="0 0 48 48" fill="none">
                  <rect
                    x="8"
                    y="12"
                    width="32"
                    height="28"
                    rx="2"
                    stroke="currentColor"
                    stroke-width="2.5"
                  />
                  <path
                    d="M16 8V16M32 8V16M8 20H40"
                    stroke="currentColor"
                    stroke-width="2.5"
                    stroke-linecap="round"
                  />
                  <path
                    d="M16 28H32M16 34H24"
                    stroke="currentColor"
                    stroke-width="2.5"
                    stroke-linecap="round"
                  />
                </svg>
              </div>
              <div class="item-title-section">
                <h4 class="item-name">
                  {{ translateProductName(inventoryItem.name) }}
                </h4>
                <div class="item-sku">SKU: {{ inventoryItem.sku }}</div>
              </div>
              <span class="stock-badge" :class="getStockStatusClass()">
                {{ getStockStatus() }}
              </span>
            </div>

            <div class="stock-summary">
              <div class="summary-card primary">
                <div class="summary-label">Quantity on Hand</div>
                <div class="summary-value">
                  {{ inventoryItem.quantity_on_hand }} units
                </div>
              </div>
              <div class="summary-card" :class="getSummaryCardClass()">
                <div class="summary-label">Stock Level</div>
                <div class="summary-value">{{ stockPercentage }}%</div>
                <div class="summary-subtitle">vs. reorder point</div>
              </div>
            </div>

            <div class="info-grid">
              <div class="info-item">
                <div class="info-label">Category</div>
                <div class="info-value">{{ inventoryItem.category }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">Location</div>
                <div class="info-value">{{ inventoryItem.location }}</div>
              </div>

              <div class="info-item">
                <div class="info-label">Reorder Point</div>
                <div class="info-value">
                  {{ inventoryItem.reorder_point }} units
                </div>
              </div>

              <div class="info-item">
                <div class="info-label">Units Remaining</div>
                <div class="info-value">
                  <span
                    :style="{
                      color:
                        inventoryItem.quantity_on_hand <=
                        inventoryItem.reorder_point
                          ? '#ef4444'
                          : '#10b981',
                    }"
                  >
                    {{
                      inventoryItem.quantity_on_hand -
                      inventoryItem.reorder_point
                    }}
                    units
                  </span>
                </div>
              </div>

              <div class="info-item">
                <div class="info-label">Unit Cost</div>
                <div class="info-value">
                  {{
                    formatCurrencyWithDecimals(
                      inventoryItem.unit_cost,
                      currentCurrency,
                      2,
                    )
                  }}
                </div>
              </div>

              <div class="info-item">
                <div class="info-label">Total Value</div>
                <div class="info-value total-value">
                  {{
                    formatCurrencyWithDecimals(totalValue, currentCurrency, 2)
                  }}
                </div>
              </div>

              <div class="info-item">
                <div class="info-label">Warehouse</div>
                <div class="info-value">
                  {{ translateWarehouse(inventoryItem.location) }}
                </div>
              </div>

              <div class="info-item">
                <div class="info-label">Status</div>
                <div class="info-value">
                  <span :class="['badge', getStockStatusClass()]">
                    {{ getStockStatus() }}
                  </span>
                </div>
              </div>
            </div>
          </div>

          <div class="modal-footer">
            <button class="btn-secondary" @click="close">Close</button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed } from "vue";
import { useI18n } from "../composables/useI18n";
import { formatCurrencyWithDecimals } from "../utils/currency";

const { currentCurrency, translateProductName, translateWarehouse } = useI18n();

// Amounts are USD; formatters convert to the active display currency

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false,
  },
  inventoryItem: {
    type: Object,
    default: null,
  },
});

const emit = defineEmits(["close"]);

const totalValue = computed(() => {
  if (!props.inventoryItem) return 0;
  return props.inventoryItem.quantity_on_hand * props.inventoryItem.unit_cost;
});

const stockPercentage = computed(() => {
  if (!props.inventoryItem || props.inventoryItem.reorder_point === 0) return 0;
  return Math.round(
    (props.inventoryItem.quantity_on_hand / props.inventoryItem.reorder_point) *
      100,
  );
});

const close = () => {
  emit("close");
};

const getStockStatus = () => {
  if (!props.inventoryItem) return "Unknown";
  if (
    props.inventoryItem.quantity_on_hand <= props.inventoryItem.reorder_point
  ) {
    return "Low Stock";
  } else if (
    props.inventoryItem.quantity_on_hand <=
    props.inventoryItem.reorder_point * 1.5
  ) {
    return "Adequate";
  } else {
    return "In Stock";
  }
};

const getStockStatusClass = () => {
  const status = getStockStatus();
  if (status === "Low Stock") return "danger";
  if (status === "Adequate") return "warning";
  return "success";
};

const getStockIconClass = () => {
  const status = getStockStatus();
  if (status === "Low Stock") return "danger-icon";
  if (status === "Adequate") return "warning-icon";
  return "success-icon";
};

const getSummaryCardClass = () => {
  const status = getStockStatus();
  if (status === "Low Stock") return "danger-card";
  if (status === "Adequate") return "warning-card";
  return "success-card";
};
</script>

<style scoped>
/* Shared modal shell: keep identical across all six modals. */
.modal-overlay {
  position: fixed;
  inset: 0;
  /* Slate scrim with no matching token; blur softens the page behind. */
  background: rgba(15, 23, 42, 0.5);
  -webkit-backdrop-filter: blur(4px);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: var(--z-modal);
  padding: var(--space-4);
}

.modal-container {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
  max-width: 700px;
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
  margin: 0;
  font-size: var(--text-xl);
  font-weight: var(--weight-bold);
  color: var(--color-text);
  letter-spacing: var(--tracking-tight);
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
  transition:
    background var(--transition-fast),
    color var(--transition-fast),
    box-shadow var(--transition-fast);
}

.close-button:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.close-button:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.modal-body {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-8);
}

.modal-footer {
  padding: var(--space-6);
  border-top: 1px solid var(--color-border);
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
}

.btn-secondary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: var(--control-height);
  padding: 0 var(--space-5);
  background: var(--color-surface-muted);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-weight: var(--weight-medium);
  font-size: var(--text-sm);
  color: var(--color-text-body);
  cursor: pointer;
  transition:
    background var(--transition-fast),
    border-color var(--transition-fast),
    box-shadow var(--transition-fast);
  font-family: inherit;
}

.btn-secondary:hover {
  background: var(--color-border);
  border-color: var(--color-border-strong);
}

.btn-secondary:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.item-header {
  display: flex;
  align-items: center;
  gap: var(--space-5);
  padding-bottom: var(--space-6);
  border-bottom: 1px solid var(--color-border);
  margin-bottom: var(--space-6);
}

.item-title-section {
  flex: 1;
  min-width: 0;
}

.item-icon {
  width: 64px;
  height: 64px;
  border-radius: var(--radius-lg);
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--color-on-accent);
  flex-shrink: 0;
}

.item-icon.success-icon {
  background: linear-gradient(
    135deg,
    var(--color-success) 0%,
    var(--color-success-text) 100%
  );
}

.item-icon.warning-icon {
  background: linear-gradient(
    135deg,
    var(--color-warning) 0%,
    var(--color-warning-text) 100%
  );
}

.item-icon.danger-icon {
  background: linear-gradient(
    135deg,
    var(--color-danger) 0%,
    var(--color-danger-text) 100%
  );
}

.item-name {
  font-size: var(--text-2xl);
  font-weight: var(--weight-bold);
  color: var(--color-text);
  margin: 0 0 var(--space-2) 0;
}

.item-sku {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  font-family: var(--font-mono);
}

.stock-badge {
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-sm);
  font-size: var(--text-sm);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: 0.025em;
  flex-shrink: 0;
}

.stock-badge.success {
  background: var(--color-success-soft);
  color: var(--color-success-text);
}

.stock-badge.warning {
  background: var(--color-warning-soft);
  color: var(--color-warning-text);
}

.stock-badge.danger {
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
}

.stock-summary {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--space-4);
  margin-bottom: var(--space-8);
}

.summary-card {
  padding: var(--space-5);
  border-radius: var(--radius-md);
  border: 2px solid;
}

.summary-card.primary {
  border-color: var(--color-accent-soft);
  background: var(--color-accent-soft);
}

.summary-card.success-card {
  border-color: var(--color-success-soft);
  background: var(--color-success-soft);
}

.summary-card.warning-card {
  border-color: var(--color-warning-soft);
  background: var(--color-warning-soft);
}

.summary-card.danger-card {
  border-color: var(--color-danger-soft);
  background: var(--color-danger-soft);
}

.summary-label {
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-text-muted);
  margin-bottom: var(--space-2);
}

.summary-value {
  font-size: var(--text-3xl);
  font-weight: var(--weight-bold);
  color: var(--color-text);
}

.summary-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  margin-top: var(--space-1);
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--space-6);
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.info-label {
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--color-text-muted);
}

.info-value {
  font-size: var(--text-base);
  color: var(--color-text);
  font-weight: var(--weight-medium);
}

.info-value.total-value {
  font-size: var(--text-lg);
  color: var(--color-accent);
  font-weight: var(--weight-bold);
}

/* Modal transition animations */
.modal-enter-active,
.modal-leave-active {
  transition: opacity var(--transition-base);
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .modal-container,
.modal-leave-active .modal-container {
  transition: transform var(--transition-base);
}

.modal-enter-from .modal-container,
.modal-leave-to .modal-container {
  transform: scale(0.95);
}

@media (prefers-reduced-motion: reduce) {
  .modal-enter-active,
  .modal-leave-active,
  .modal-enter-active .modal-container,
  .modal-leave-active .modal-container {
    transition: none;
  }

  .modal-enter-from .modal-container,
  .modal-leave-to .modal-container {
    transform: none;
  }
}
</style>
