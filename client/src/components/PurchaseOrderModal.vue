<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="isOpen && backlogItem" class="modal-overlay" @click="close">
        <div class="modal-container" @click.stop>
          <div class="modal-header">
            <h3 class="modal-title">
              {{
                mode === "view"
                  ? t("purchaseOrder.viewTitle")
                  : t("purchaseOrder.createTitle")
              }}
            </h3>
            <button
              class="close-button"
              :aria-label="t('common.close')"
              @click="close"
            >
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
            <div class="info-grid item-summary">
              <div class="info-item">
                <div class="info-label">{{ t("purchaseOrder.orderId") }}</div>
                <div class="info-value mono">{{ backlogItem.order_id }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t("purchaseOrder.sku") }}</div>
                <div class="info-value mono">{{ backlogItem.item_sku }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t("purchaseOrder.itemName") }}</div>
                <div class="info-value">
                  {{ translateProductName(backlogItem.item_name) }}
                </div>
              </div>
              <div class="info-item">
                <div class="info-label">{{ t("purchaseOrder.shortage") }}</div>
                <div class="info-value danger">
                  {{ t("purchaseOrder.units", { count: shortage }) }}
                </div>
              </div>
            </div>

            <!-- View mode -->
            <template v-if="mode === 'view'">
              <div v-if="loadingPO" class="state-message">
                {{ t("common.loading") }}
              </div>
              <div v-else-if="loadError" class="form-error" role="alert">
                {{ loadError }}
              </div>
              <div v-else-if="purchaseOrder" class="info-grid">
                <div class="info-item">
                  <div class="info-label">
                    {{ t("purchaseOrder.poNumber") }}
                  </div>
                  <div class="info-value mono">{{ purchaseOrder.id }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">{{ t("purchaseOrder.status") }}</div>
                  <div class="info-value">{{ purchaseOrder.status }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">
                    {{ t("purchaseOrder.supplierName") }}
                  </div>
                  <div class="info-value">
                    {{ purchaseOrder.supplier_name }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">
                    {{ t("purchaseOrder.quantity") }}
                  </div>
                  <div class="info-value">{{ purchaseOrder.quantity }}</div>
                </div>
                <div class="info-item">
                  <div class="info-label">
                    {{ t("purchaseOrder.unitCost") }}
                  </div>
                  <div class="info-value">
                    {{ formatMoney(purchaseOrder.unit_cost) }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">
                    {{ t("purchaseOrder.totalCost") }}
                  </div>
                  <div class="info-value">
                    {{
                      formatMoney(
                        purchaseOrder.quantity * purchaseOrder.unit_cost,
                      )
                    }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">
                    {{ t("purchaseOrder.expectedDelivery") }}
                  </div>
                  <div class="info-value">
                    {{ formatDate(purchaseOrder.expected_delivery_date) }}
                  </div>
                </div>
                <div class="info-item">
                  <div class="info-label">
                    {{ t("purchaseOrder.createdDate") }}
                  </div>
                  <div class="info-value">
                    {{ formatDate(purchaseOrder.created_date) }}
                  </div>
                </div>
                <div class="info-item full-width">
                  <div class="info-label">
                    {{ t("purchaseOrder.notesLabel") }}
                  </div>
                  <div class="info-value">
                    {{ purchaseOrder.notes || t("purchaseOrder.noNotes") }}
                  </div>
                </div>
              </div>
            </template>

            <!-- Create mode -->
            <form v-else id="po-form" class="po-form" @submit.prevent="submit">
              <div class="form-group">
                <label class="info-label" for="po-supplier">{{
                  t("purchaseOrder.supplierName")
                }}</label>
                <input
                  id="po-supplier"
                  v-model="form.supplier_name"
                  class="po-input"
                  type="text"
                  :placeholder="t('purchaseOrder.supplierPlaceholder')"
                  :disabled="submitting"
                />
              </div>
              <div class="form-row">
                <div class="form-group">
                  <label class="info-label" for="po-quantity">{{
                    t("purchaseOrder.quantity")
                  }}</label>
                  <input
                    id="po-quantity"
                    v-model.number="form.quantity"
                    class="po-input"
                    type="number"
                    min="1"
                    step="1"
                    :disabled="submitting"
                  />
                </div>
                <div class="form-group">
                  <label class="info-label" for="po-cost"
                    >{{ t("purchaseOrder.unitCost") }} ({{
                      currentCurrency
                    }})</label
                  >
                  <input
                    id="po-cost"
                    v-model.number="form.unit_cost"
                    class="po-input"
                    type="number"
                    min="0"
                    :step="currentCurrency === 'JPY' ? 1 : 0.01"
                    :disabled="submitting"
                  />
                </div>
                <div class="form-group">
                  <label class="info-label" for="po-date">{{
                    t("purchaseOrder.expectedDelivery")
                  }}</label>
                  <input
                    id="po-date"
                    v-model="form.expected_delivery_date"
                    class="po-input"
                    type="date"
                    :disabled="submitting"
                  />
                </div>
              </div>
              <div class="form-group">
                <label class="info-label" for="po-notes">{{
                  t("purchaseOrder.notes")
                }}</label>
                <textarea
                  id="po-notes"
                  v-model="form.notes"
                  class="po-input po-textarea"
                  rows="3"
                  :placeholder="t('purchaseOrder.notesPlaceholder')"
                  :disabled="submitting"
                ></textarea>
              </div>
              <div class="total-row">
                <span class="info-label">{{
                  t("purchaseOrder.totalCost")
                }}</span>
                <span class="total-value">{{ formatMoney(totalCostUSD) }}</span>
              </div>
              <div v-if="submitError" class="form-error" role="alert">
                {{ submitError }}
              </div>
            </form>
          </div>

          <div class="modal-footer">
            <button class="btn-secondary" type="button" @click="close">
              {{ t("common.close") }}
            </button>
            <button
              v-if="mode === 'create'"
              class="btn-primary"
              type="submit"
              form="po-form"
              :disabled="!isValid || submitting"
            >
              {{
                submitting
                  ? t("purchaseOrder.submitting")
                  : t("purchaseOrder.submit")
              }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import {
  ref,
  reactive,
  computed,
  watch,
  onMounted,
  onBeforeUnmount,
} from "vue";
import { api } from "../api";
import { useI18n } from "../composables/useI18n";
import { formatCurrencyWithDecimals, fromUSD, toUSD } from "../utils/currency";

const { t, translateProductName, currentCurrency } = useI18n();

const props = defineProps({
  isOpen: { type: Boolean, default: false },
  backlogItem: { type: Object, default: null },
  // 'create' | 'view'
  mode: { type: String, default: "create" },
});

const emit = defineEmits(["close", "po-created"]);

const form = reactive({
  supplier_name: "",
  quantity: null,
  unit_cost: null,
  expected_delivery_date: "",
  notes: "",
});
const submitting = ref(false);
const submitError = ref(null);
const purchaseOrder = ref(null);
const loadingPO = ref(false);
const loadError = ref(null);

const shortage = computed(() => {
  if (!props.backlogItem) return 0;
  return (
    props.backlogItem.quantity_needed - props.backlogItem.quantity_available
  );
});

// form.unit_cost is typed in the ACTIVE display currency. Currency boundary:
// convert to USD here and on submit; the server only ever sees/stores USD.
const unitCostUSD = computed(() =>
  toUSD(Number(form.unit_cost) || 0, currentCurrency.value),
);

const totalCostUSD = computed(
  () => (Number(form.quantity) || 0) * unitCostUSD.value,
);

// If the language/currency is switched mid-form, re-express the typed amount in the
// new currency so it still represents the same USD price (no silent 150x change).
watch(currentCurrency, (next, prev) => {
  if (form.unit_cost === null || form.unit_cost === "" || next === prev) return;
  const usd = toUSD(Number(form.unit_cost) || 0, prev);
  const converted = fromUSD(usd, next);
  form.unit_cost =
    next === "JPY" ? converted : Math.round(converted * 100) / 100;
});

// Mirrors backend rules: non-empty supplier, quantity and unit cost > 0, valid date
const isValid = computed(() => {
  const date = new Date(form.expected_delivery_date);
  return (
    form.supplier_name.trim().length > 0 &&
    Number.isInteger(form.quantity) &&
    form.quantity > 0 &&
    Number(form.unit_cost) > 0 &&
    !isNaN(date.getTime())
  );
});

// Takes a USD amount and formats it in the active display currency.
const formatMoney = (usdAmount) =>
  formatCurrencyWithDecimals(Number(usdAmount) || 0, currentCurrency.value, 2);

const formatDate = (dateString) => {
  if (!dateString) return "N/A";
  // Date-only strings ('YYYY-MM-DD') parse as UTC and can display a day early in
  // negative-offset timezones, so anchor them to local midnight instead.
  const date = new Date(
    /^\d{4}-\d{2}-\d{2}$/.test(dateString)
      ? `${dateString}T00:00:00`
      : dateString,
  );
  if (isNaN(date.getTime())) return dateString;
  return date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });
};

const resetForm = () => {
  form.supplier_name = "";
  form.quantity = shortage.value > 0 ? shortage.value : null;
  form.unit_cost = null;
  form.expected_delivery_date = "";
  form.notes = "";
  submitError.value = null;
  submitting.value = false;
};

const loadPO = async () => {
  purchaseOrder.value = null;
  loadError.value = null;
  loadingPO.value = true;
  // Capture the id so a stale response from a previously opened item is ignored
  const requestedId = props.backlogItem.id;
  try {
    const po = await api.getPurchaseOrderByBacklogItem(requestedId);
    if (props.backlogItem?.id === requestedId) purchaseOrder.value = po;
  } catch (err) {
    if (props.backlogItem?.id !== requestedId) return;
    loadError.value =
      err.response?.status === 404
        ? t("purchaseOrder.notFound")
        : t("purchaseOrder.loadError");
    console.error("Failed to load purchase order:", err);
  } finally {
    if (props.backlogItem?.id === requestedId) loadingPO.value = false;
  }
};

const submit = async () => {
  if (!isValid.value || submitting.value) return;
  submitting.value = true;
  submitError.value = null;
  try {
    const payload = {
      backlog_item_id: props.backlogItem.id,
      supplier_name: form.supplier_name.trim(),
      quantity: form.quantity,
      // Always USD to the server, regardless of the currency the user typed in
      unit_cost: unitCostUSD.value,
      expected_delivery_date: form.expected_delivery_date,
    };
    const notes = form.notes.trim();
    if (notes) payload.notes = notes;
    const po = await api.createPurchaseOrder(payload);
    emit("po-created", po);
  } catch (err) {
    // 409 means another PO already exists for this item
    submitError.value =
      err.response?.status === 409
        ? t("purchaseOrder.alreadyExists")
        : t("purchaseOrder.createError");
    console.error("Failed to create purchase order:", err);
  } finally {
    submitting.value = false;
  }
};

const close = () => emit("close");

const onKeydown = (e) => {
  if (e.key === "Escape" && props.isOpen) close();
};

// (Re)initialise whenever the modal opens or switches item/mode
watch(
  () => [props.isOpen, props.backlogItem?.id, props.mode],
  ([open]) => {
    if (!open || !props.backlogItem) return;
    if (props.mode === "view") loadPO();
    else resetForm();
  },
  { immediate: true },
);

onMounted(() => document.addEventListener("keydown", onKeydown));
onBeforeUnmount(() => document.removeEventListener("keydown", onKeydown));
</script>

<style scoped>
/* Shared modal shell: keep identical across all modals. */
.modal-overlay {
  position: fixed;
  inset: 0;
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

.btn-secondary,
.btn-primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  height: var(--control-height);
  padding: 0 var(--space-5);
  border-radius: var(--radius-md);
  font-weight: var(--weight-medium);
  font-size: var(--text-sm);
  cursor: pointer;
  font-family: inherit;
  transition:
    background var(--transition-fast),
    border-color var(--transition-fast),
    box-shadow var(--transition-fast);
}

.btn-secondary {
  background: var(--color-surface-muted);
  border: 1px solid var(--color-border);
  color: var(--color-text-body);
}

.btn-secondary:hover {
  background: var(--color-border);
  border-color: var(--color-border-strong);
}

.btn-primary {
  background: var(--color-accent);
  border: 1px solid var(--color-accent);
  color: var(--color-on-accent);
}

.btn-primary:hover:not(:disabled) {
  filter: brightness(0.92);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-secondary:focus-visible,
.btn-primary:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: var(--space-6);
}

.item-summary {
  padding-bottom: var(--space-6);
  margin-bottom: var(--space-6);
  border-bottom: 1px solid var(--color-border);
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
  word-break: break-word;
}

.info-value.mono {
  font-family: var(--font-mono);
  color: var(--color-accent);
}

.info-value.danger {
  color: var(--color-danger);
}

.po-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}

.form-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: var(--space-4);
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.po-input {
  height: var(--control-height);
  padding: 0 var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-family: inherit;
  color: var(--color-text);
  background: var(--color-surface);
  box-sizing: border-box;
  width: 100%;
}

.po-textarea {
  height: auto;
  padding: var(--space-2) var(--space-3);
  resize: vertical;
}

.po-input:focus-visible {
  outline: none;
  border-color: var(--color-accent);
  box-shadow: var(--focus-ring);
}

.po-input:disabled {
  background: var(--color-surface-muted);
  cursor: not-allowed;
}

.total-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-4);
  background: var(--color-surface-muted);
  border-radius: var(--radius-md);
}

.total-value {
  font-size: var(--text-xl);
  font-weight: var(--weight-bold);
  color: var(--color-text);
}

.form-error {
  padding: var(--space-3) var(--space-4);
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
}

.state-message {
  color: var(--color-text-muted);
  text-align: center;
  padding: var(--space-6);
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
