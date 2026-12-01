<template>
  <div class="backlog">
    <div class="page-header">
      <h2>{{ t("backlog.title") }}</h2>
      <p>{{ t("backlog.description") }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t("backlog.loading") }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="stats-grid">
        <div class="stat-card danger">
          <div class="stat-label">{{ t("backlog.highPriority") }}</div>
          <div class="stat-value">{{ highPriorityCount }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t("backlog.mediumPriority") }}</div>
          <div class="stat-value">{{ mediumPriorityCount }}</div>
        </div>
        <div class="stat-card info">
          <div class="stat-label">{{ t("backlog.lowPriority") }}</div>
          <div class="stat-value">{{ lowPriorityCount }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t("backlog.totalItems") }}</div>
          <div class="stat-value">{{ backlogItems.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t("backlog.itemsTitle") }}</h3>
        </div>
        <div v-if="backlogItems.length === 0" class="empty-state">
          <svg
            v-if="!hasActiveFilters"
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 20 20"
            fill="currentColor"
            class="success-icon"
          >
            <path
              fill-rule="evenodd"
              d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
              clip-rule="evenodd"
            />
          </svg>
          <p :class="['empty-text', { success: !hasActiveFilters }]">
            {{
              hasActiveFilters ? t("backlog.noMatches") : t("backlog.noItems")
            }}
          </p>
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t("dashboard.inventoryShortages.orderId") }}</th>
                <th>{{ t("dashboard.inventoryShortages.sku") }}</th>
                <th>{{ t("dashboard.inventoryShortages.itemName") }}</th>
                <th>{{ t("dashboard.inventoryShortages.quantityNeeded") }}</th>
                <th>
                  {{ t("dashboard.inventoryShortages.quantityAvailable") }}
                </th>
                <th>{{ t("dashboard.inventoryShortages.shortage") }}</th>
                <th>{{ t("dashboard.inventoryShortages.daysDelayed") }}</th>
                <th>{{ t("dashboard.inventoryShortages.priority") }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in backlogItems" :key="item.id">
                <td>
                  <strong>{{ item.order_id }}</strong>
                </td>
                <td>
                  <strong>{{ item.item_sku }}</strong>
                </td>
                <td>{{ translateProductName(item.item_name) }}</td>
                <td>{{ item.quantity_needed }}</td>
                <td>{{ item.quantity_available }}</td>
                <td>
                  <span class="badge danger">
                    {{ item.quantity_needed - item.quantity_available }}
                    {{ t("dashboard.inventoryShortages.unitsShort") }}
                  </span>
                </td>
                <td>
                  <span
                    :class="[
                      'days-delayed',
                      item.days_delayed > 7 ? 'overdue' : 'delayed',
                    ]"
                  >
                    {{ item.days_delayed }}
                    {{
                      t(
                        item.days_delayed === 1
                          ? "dashboard.inventoryShortages.day"
                          : "dashboard.inventoryShortages.days",
                      )
                    }}
                  </span>
                </td>
                <td>
                  <span :class="['badge', item.priority]">
                    {{ t(`priority.${item.priority}`) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, watch } from "vue";
import { api } from "../api";
import { useFilters } from "../composables/useFilters";
import { useI18n } from "../composables/useI18n";

export default {
  name: "Backlog",
  setup() {
    const { t, translateProductName } = useI18n();
    const loading = ref(true);
    const error = ref(null);
    // Filtered server-side by each item's parent order, so used as returned.
    const backlogItems = ref([]);

    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      hasActiveFilters,
      getCurrentFilters,
    } = useFilters();

    const highPriorityCount = computed(
      () => backlogItems.value.filter((i) => i.priority === "high").length,
    );
    const mediumPriorityCount = computed(
      () => backlogItems.value.filter((i) => i.priority === "medium").length,
    );
    const lowPriorityCount = computed(
      () => backlogItems.value.filter((i) => i.priority === "low").length,
    );

    const loadBacklog = async () => {
      try {
        loading.value = true;
        error.value = null;
        backlogItems.value = await api.getBacklog(getCurrentFilters());
      } catch (err) {
        error.value = t("backlog.loadError", { message: err.message });
      } finally {
        loading.value = false;
      }
    };

    watch(
      [selectedPeriod, selectedLocation, selectedCategory, selectedStatus],
      () => {
        loadBacklog();
      },
    );

    onMounted(loadBacklog);

    return {
      t,
      translateProductName,
      loading,
      error,
      backlogItems,
      hasActiveFilters,
      highPriorityCount,
      mediumPriorityCount,
      lowPriorityCount,
    };
  },
};
</script>

<style scoped>
.empty-state {
  padding: var(--space-12);
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-4);
}

.success-icon {
  width: 48px;
  height: 48px;
  color: var(--color-success);
}

.empty-text {
  font-size: var(--text-lg);
  font-weight: 600;
  margin: 0;
  color: var(--color-text-muted);
}

.empty-text.success {
  color: var(--color-success);
}

/* Danger above 7 days delayed, warning otherwise */
.days-delayed.overdue {
  color: var(--color-danger);
}

.days-delayed.delayed {
  color: var(--color-warning);
}
</style>
