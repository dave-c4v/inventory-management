<template>
  <div class="inventory">
    <div class="page-header">
      <h2>{{ t("inventory.title") }}</h2>
      <p>{{ t("inventory.description") }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t("common.loading") }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">
            {{ t("inventory.stockLevels") }} ({{ filteredItems.length }}
            {{ t("inventory.skus") }})
          </h3>
          <div class="header-controls">
            <div class="search-box">
              <svg
                class="search-icon"
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 20 20"
                fill="currentColor"
              >
                <path
                  fill-rule="evenodd"
                  d="M8 4a4 4 0 100 8 4 4 0 000-8zM2 8a6 6 0 1110.89 3.476l4.817 4.817a1 1 0 01-1.414 1.414l-4.816-4.816A6 6 0 012 8z"
                  clip-rule="evenodd"
                />
              </svg>
              <input
                v-model="searchQuery"
                type="text"
                :placeholder="t('inventory.searchPlaceholder')"
                class="search-input"
              />
              <button
                v-if="searchQuery"
                @click="searchQuery = ''"
                class="clear-search"
                :title="t('inventory.clearSearch')"
              >
                <svg
                  xmlns="http://www.w3.org/2000/svg"
                  viewBox="0 0 20 20"
                  fill="currentColor"
                >
                  <path
                    fill-rule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                    clip-rule="evenodd"
                  />
                </svg>
              </button>
            </div>
            <button
              type="button"
              class="export-btn"
              :disabled="filteredItems.length === 0"
              :title="t('inventory.exportCsvTitle')"
              @click="exportCsv"
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="0 0 20 20"
                fill="currentColor"
                aria-hidden="true"
              >
                <path
                  fill-rule="evenodd"
                  d="M3 17a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm3.293-7.707a1 1 0 011.414 0L9 10.586V3a1 1 0 112 0v7.586l1.293-1.293a1 1 0 111.414 1.414l-3 3a1 1 0 01-1.414 0l-3-3a1 1 0 010-1.414z"
                  clip-rule="evenodd"
                />
              </svg>
              {{ t("inventory.exportCsv") }}
            </button>
          </div>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t("inventory.table.sku") }}</th>
                <th>{{ t("inventory.table.itemName") }}</th>
                <th>{{ t("inventory.table.category") }}</th>
                <th>{{ t("inventory.table.quantityOnHand") }}</th>
                <th>{{ t("inventory.table.reorderPoint") }}</th>
                <th>{{ t("inventory.table.unitCost") }}</th>
                <th>{{ t("inventory.table.totalValue") }}</th>
                <th>{{ t("inventory.table.location") }}</th>
                <th>{{ t("inventory.table.status") }}</th>
              </tr>
            </thead>
            <tbody>
              <tr
                v-for="item in filteredItems"
                :key="item.id"
                class="clickable-row"
                @click="showItemDetail(item)"
              >
                <td>
                  <strong>{{ item.sku }}</strong>
                </td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>{{ translateCategory(item.category) }}</td>
                <td>
                  <strong>{{ item.quantity_on_hand }}</strong>
                </td>
                <td>{{ item.reorder_point }}</td>
                <td>
                  {{
                    formatCurrencyWithDecimals(
                      item.unit_cost,
                      selectedCurrency,
                      2,
                    )
                  }}
                </td>
                <td>
                  <strong>{{
                    formatCurrencyWithDecimals(
                      item.quantity_on_hand * item.unit_cost,
                      selectedCurrency,
                      2,
                    )
                  }}</strong>
                </td>
                <td>{{ translateWarehouse(item.location) }}</td>
                <td>
                  <span :class="['badge', getStockStatusClass(item)]">
                    {{ getStockStatus(item) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <InventoryDetailModal
      :is-open="showItemModal"
      :inventory-item="selectedItem"
      @close="showItemModal = false"
    />
  </div>
</template>

<script>
import { ref, onMounted, watch, computed } from "vue";
import { api } from "../api";
import { useFilters } from "../composables/useFilters";
import { useI18n } from "../composables/useI18n";
import InventoryDetailModal from "../components/InventoryDetailModal.vue";
import { formatCurrencyWithDecimals } from "../utils/currency";
import { toCsv, downloadCsv } from "../utils/csv";

export default {
  name: "Inventory",
  components: {
    InventoryDetailModal,
  },
  setup() {
    const { t, currentCurrency, translateProductName, translateWarehouse } =
      useI18n();

    // Item costs are USD; formatters convert to the active display currency
    const selectedCurrency = currentCurrency;

    const loading = ref(true);
    const error = ref(null);
    const items = ref([]);
    const searchQuery = ref("");

    // Modal state
    const showItemModal = ref(false);
    const selectedItem = ref(null);

    // Use shared filters
    const { selectedLocation, selectedCategory, getCurrentFilters } =
      useFilters();

    // Stock status order for sorting (using status keys)
    const STATUS_ORDER = { lowStock: 0, adequate: 1, inStock: 2 };

    // Get stock status key (for sorting and translation)
    const getStockStatusKey = (item) => {
      if (item.quantity_on_hand <= item.reorder_point) {
        return "lowStock";
      } else if (item.quantity_on_hand <= item.reorder_point * 1.5) {
        return "adequate";
      } else {
        return "inStock";
      }
    };

    // Computed property to filter items by search query and sort by stock status
    const filteredItems = computed(() => {
      let filtered = items.value;

      // Apply search filter if query exists
      if (searchQuery.value.trim()) {
        const query = searchQuery.value.toLowerCase().trim();
        filtered = filtered.filter((item) =>
          item.name.toLowerCase().includes(query),
        );
      }

      // Sort by stock status: Low Stock first, then Adequate, then In Stock
      // Always create a copy to avoid mutating the original array
      return filtered.slice().sort((a, b) => {
        const statusA = getStockStatusKey(a);
        const statusB = getStockStatusKey(b);
        return STATUS_ORDER[statusA] - STATUS_ORDER[statusB];
      });
    });

    const loadInventory = async () => {
      try {
        loading.value = true;
        const filters = getCurrentFilters();
        // Inventory doesn't support month/status filters, only warehouse and category
        items.value = await api.getInventory({
          warehouse: filters.warehouse,
          category: filters.category,
        });
      } catch (err) {
        error.value = "Failed to load inventory: " + err.message;
      } finally {
        loading.value = false;
      }
    };

    // Watch for filter changes and reload data
    watch([selectedLocation, selectedCategory], () => {
      loadInventory();
    });

    const getStockStatus = (item) => {
      const key = getStockStatusKey(item);
      return t(`status.${key}`);
    };

    const getStockStatusClass = (item) => {
      if (item.quantity_on_hand <= item.reorder_point) {
        return "danger";
      } else if (item.quantity_on_hand <= item.reorder_point * 1.5) {
        return "warning";
      } else {
        return "success";
      }
    };

    const translateCategory = (category) => {
      const categoryMap = {
        "Circuit Boards": t("categories.circuitBoards"),
        Sensors: t("categories.sensors"),
        Actuators: t("categories.actuators"),
        Controllers: t("categories.controllers"),
        "Power Supplies": t("categories.powerSupplies"),
      };
      return categoryMap[category] || category;
    };

    const showItemDetail = (item) => {
      selectedItem.value = item;
      showItemModal.value = true;
    };

    // Local (not UTC) date so the filename matches the user's calendar day
    const todayStamp = () => {
      const d = new Date();
      const pad = (n) => String(n).padStart(2, "0");
      return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
    };

    // Export exactly what the table shows (filters + search + sort).
    // Numbers are emitted raw (no currency symbol / separators) so
    // spreadsheets parse them; total is rounded to cents.
    const exportCsv = () => {
      if (filteredItems.value.length === 0) return;
      const columns = [
        { header: t("inventory.table.sku"), value: (i) => i.sku },
        {
          header: t("inventory.table.itemName"),
          value: (i) => translateProductName(i.name),
        },
        {
          header: t("inventory.table.category"),
          value: (i) => translateCategory(i.category),
        },
        {
          header: t("inventory.table.quantityOnHand"),
          value: (i) => i.quantity_on_hand,
        },
        {
          header: t("inventory.table.reorderPoint"),
          value: (i) => i.reorder_point,
        },
        { header: t("inventory.table.unitCost"), value: (i) => i.unit_cost },
        {
          header: t("inventory.table.totalValue"),
          value: (i) =>
            Math.round(i.quantity_on_hand * i.unit_cost * 100) / 100,
        },
        {
          header: t("inventory.table.location"),
          value: (i) => translateWarehouse(i.location),
        },
        {
          header: t("inventory.table.status"),
          value: (i) => getStockStatus(i),
        },
      ];
      downloadCsv(
        `inventory-${todayStamp()}.csv`,
        toCsv(filteredItems.value, columns),
      );
    };

    onMounted(loadInventory);

    return {
      t,
      loading,
      error,
      items,
      searchQuery,
      filteredItems,
      getStockStatus,
      getStockStatusClass,
      translateCategory,
      showItemModal,
      selectedItem,
      showItemDetail,
      selectedCurrency,
      formatCurrencyWithDecimals,
      translateProductName,
      translateWarehouse,
      exportCsv,
    };
  },
};
</script>

<style scoped>
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-6);
  padding: var(--space-5) var(--space-6);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: 1rem;
  font-weight: 600;
  color: var(--color-text);
  margin: 0;
}

.search-box {
  position: relative;
  display: flex;
  align-items: center;
  min-width: 300px;
}

.search-icon {
  position: absolute;
  left: var(--space-3);
  width: 18px;
  height: 18px;
  color: var(--color-text-subtle);
  pointer-events: none;
}

.search-input {
  width: 100%;
  padding: var(--space-2) var(--space-10) var(--space-2) var(--space-10);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  color: var(--color-text);
  background: var(--color-bg);
  transition: all var(--transition-base);
}

.search-input:focus {
  outline: none;
  border-color: var(--color-accent);
  background: var(--color-surface);
}

.search-input:focus-visible {
  box-shadow: var(--focus-ring);
}

.search-input::placeholder {
  color: var(--color-text-subtle);
}

.clear-search {
  position: absolute;
  right: var(--space-2);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-1);
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  color: var(--color-text-subtle);
  cursor: pointer;
  transition: all var(--transition-base);
}

.clear-search:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.clear-search:hover {
  background: var(--color-border);
  color: var(--color-text-muted);
}

.clear-search svg {
  width: 18px;
  height: 18px;
}

.header-controls {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.export-btn {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  height: var(--control-height);
  padding: 0 var(--space-4);
  background: var(--color-surface);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-md);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  color: var(--color-text);
  white-space: nowrap;
  cursor: pointer;
  transition: all var(--transition-base);
}

.export-btn svg {
  width: 16px;
  height: 16px;
}

.export-btn:hover:not(:disabled) {
  background: var(--color-surface-muted);
}

.export-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.export-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.loading,
.error {
  padding: var(--space-8);
  text-align: center;
  color: var(--color-text-muted);
}

.error {
  color: var(--color-danger);
}

.clickable-row {
  cursor: pointer;
  transition: background-color var(--transition-fast);
}

.clickable-row:hover {
  background: var(--color-accent-soft) !important;
}

.clickable-row:focus-visible {
  outline: none;
  box-shadow: inset var(--focus-ring);
}
</style>
