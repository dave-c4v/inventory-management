<template>
  <div class="reports">
    <div class="page-header">
      <h2>{{ t("reports.title") }}</h2>
      <p>{{ t("reports.description") }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t("reports.loading") }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else-if="isEmpty" class="loading">{{ t("reports.noData") }}</div>
    <div v-else>
      <!-- Quarterly Performance -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t("reports.quarterlyPerformance") }}</h3>
        </div>
        <div class="table-container">
          <table class="reports-table">
            <thead>
              <tr>
                <th>{{ t("reports.quarter") }}</th>
                <th>{{ t("reports.totalOrders") }}</th>
                <th>{{ t("reports.totalRevenue") }}</th>
                <th>{{ t("reports.avgOrderValue") }}</th>
                <th>{{ t("reports.fulfillmentRate") }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="q in quarterlyData" :key="q.quarter">
                <td>
                  <strong>{{ q.quarter }}</strong>
                </td>
                <td>{{ q.total_orders }}</td>
                <td>{{ formatMoney(q.total_revenue) }}</td>
                <td>{{ formatMoney(q.avg_order_value) }}</td>
                <td>
                  <span :class="getFulfillmentClass(q.fulfillment_rate)">
                    {{ q.fulfillment_rate }}%
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Monthly Trends Chart -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t("reports.monthlyRevenueTrend") }}</h3>
        </div>
        <div class="chart-container">
          <div
            class="bar-chart"
            role="img"
            :aria-label="t('reports.chartLabel')"
          >
            <div
              v-for="row in monthlyRows"
              :key="row.month"
              class="bar-wrapper"
            >
              <div class="bar-container">
                <div
                  class="bar"
                  :style="{ height: getBarHeight(row.revenue) + 'px' }"
                  :title="formatMoney(row.revenue)"
                ></div>
              </div>
              <div class="bar-label">{{ row.label }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Month-over-Month Comparison -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t("reports.monthOverMonth") }}</h3>
        </div>
        <div class="table-container">
          <table class="reports-table">
            <thead>
              <tr>
                <th>{{ t("reports.month") }}</th>
                <th>{{ t("reports.orders") }}</th>
                <th>{{ t("reports.revenue") }}</th>
                <th>{{ t("reports.change") }}</th>
                <th>{{ t("reports.growthRate") }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in monthlyRows" :key="row.month">
                <td>
                  <strong>{{ row.label }}</strong>
                </td>
                <td>{{ row.order_count }}</td>
                <td>{{ formatMoney(row.revenue) }}</td>
                <td>
                  <span v-if="row.hasPrevious" :class="row.changeClass">
                    {{ row.changeText }}
                  </span>
                  <span v-else>-</span>
                </td>
                <td>
                  <span v-if="row.hasPrevious" :class="row.changeClass">
                    {{ row.growthText }}
                  </span>
                  <span v-else>-</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Summary Stats -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t("reports.totalRevenueYTD") }}</div>
          <div class="stat-value">{{ formatMoney(totalRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t("reports.avgMonthlyRevenue") }}</div>
          <div class="stat-value">{{ formatMoney(avgMonthlyRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t("reports.totalOrdersYTD") }}</div>
          <div class="stat-value">{{ totalOrders }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t("reports.bestQuarter") }}</div>
          <div class="stat-value">{{ bestQuarter }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from "vue";
import { api } from "../api";
import { useFilters } from "../composables/useFilters";
import { useI18n } from "../composables/useI18n";
import { formatCurrency } from "../utils/currency";

const MONTH_KEYS = [
  "jan",
  "feb",
  "mar",
  "apr",
  "may",
  "jun",
  "jul",
  "aug",
  "sep",
  "oct",
  "nov",
  "dec",
];
const MAX_BAR_HEIGHT = 200;

export default {
  name: "Reports",
  setup() {
    const { t, currentCurrency } = useI18n();
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters,
    } = useFilters();

    const loading = ref(true);
    const error = ref(null);
    const quarterlyData = ref([]);
    const monthlyData = ref([]);

    const loadData = async () => {
      loading.value = true;
      error.value = null;
      try {
        const filters = getCurrentFilters();
        const [quarterly, monthly] = await Promise.all([
          api.getQuarterlyReports(filters),
          api.getMonthlyTrends(filters),
        ]);
        quarterlyData.value = quarterly;
        monthlyData.value = monthly;
      } catch (err) {
        error.value = t("reports.loadError", { message: err.message });
        console.error("Failed to load reports:", err);
      } finally {
        loading.value = false;
      }
    };

    watch(
      [selectedPeriod, selectedLocation, selectedCategory, selectedStatus],
      loadData,
    );

    const formatMoney = (value) => formatCurrency(value, currentCurrency.value);

    // Convert YYYY-MM to a localized "Mon YYYY" label; malformed input is returned as-is.
    const formatMonth = (monthStr) => {
      const match = /^(\d{4})-(\d{2})$/.exec(monthStr || "");
      if (!match) return monthStr;
      const key = MONTH_KEYS[parseInt(match[2], 10) - 1];
      if (!key) return monthStr;
      // Word order is locale-specific ("Jan 2025" vs. "2025年1月"), so it lives in the locale file
      return t("reports.monthYear", {
        month: t(`months.${key}`),
        year: match[1],
      });
    };

    const maxRevenue = computed(() =>
      monthlyData.value.reduce((max, m) => Math.max(max, m.revenue), 0),
    );

    const getBarHeight = (revenue) => {
      if (maxRevenue.value === 0) return 0;
      return (revenue / maxRevenue.value) * MAX_BAR_HEIGHT;
    };

    // Rows for the chart and MoM table, with change vs. the previous month precomputed.
    const monthlyRows = computed(() =>
      monthlyData.value.map((m, index) => {
        const previous = index > 0 ? monthlyData.value[index - 1] : null;
        const row = {
          ...m,
          label: formatMonth(m.month),
          hasPrevious: !!previous,
        };
        if (previous) {
          const change = m.revenue - previous.revenue;
          const sign = change > 0 ? "+" : change < 0 ? "-" : "";
          row.changeClass =
            change > 0
              ? "positive-change"
              : change < 0
                ? "negative-change"
                : "";
          row.changeText = sign + formatMoney(Math.abs(change));
          if (previous.revenue === 0) {
            row.growthText = t("reports.notApplicable");
          } else {
            const rate = (change / previous.revenue) * 100;
            row.growthText = (rate > 0 ? "+" : "") + rate.toFixed(1) + "%";
          }
        }
        return row;
      }),
    );

    const totalRevenue = computed(() =>
      monthlyData.value.reduce((sum, m) => sum + m.revenue, 0),
    );
    const avgMonthlyRevenue = computed(() =>
      monthlyData.value.length > 0
        ? totalRevenue.value / monthlyData.value.length
        : 0,
    );
    const totalOrders = computed(() =>
      monthlyData.value.reduce((sum, m) => sum + m.order_count, 0),
    );
    const bestQuarter = computed(() => {
      let best = null;
      for (const q of quarterlyData.value) {
        if (
          q.total_revenue > 0 &&
          (!best || q.total_revenue > best.total_revenue)
        ) {
          best = q;
        }
      }
      return best ? best.quarter : "-";
    });

    const isEmpty = computed(
      () => quarterlyData.value.length === 0 && monthlyData.value.length === 0,
    );

    const getFulfillmentClass = (rate) => {
      if (rate >= 90) return "badge success";
      if (rate >= 75) return "badge warning";
      return "badge danger";
    };

    onMounted(loadData);

    return {
      t,
      loading,
      error,
      isEmpty,
      quarterlyData,
      monthlyRows,
      totalRevenue,
      avgMonthlyRevenue,
      totalOrders,
      bestQuarter,
      formatMoney,
      getBarHeight,
      getFulfillmentClass,
    };
  },
};
</script>

<style scoped>
.reports {
  padding: 0;
}

.card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--card-padding);
  border: 1px solid var(--color-border);
  margin-bottom: var(--section-gap);
}

.card-header {
  margin-bottom: var(--space-6);
}

.card-title {
  font-size: var(--text-xl);
  font-weight: 600;
  color: var(--color-text);
  margin: 0;
}

.reports-table {
  width: 100%;
  border-collapse: collapse;
}

.reports-table th {
  background: var(--color-bg);
  padding: var(--space-3);
  text-align: left;
  font-weight: 600;
  color: var(--color-text-muted);
  border-bottom: 2px solid var(--color-border);
}

.reports-table td {
  padding: var(--space-3);
  border-bottom: 1px solid var(--color-border);
}

.reports-table tr:hover {
  background: var(--color-bg);
}

.chart-container {
  padding: var(--space-8) var(--space-4);
  min-height: 300px;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 250px;
  gap: var(--space-2);
}

.bar-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  max-width: 80px;
}

.bar-container {
  height: 200px;
  display: flex;
  align-items: flex-end;
  width: 100%;
}

.bar {
  width: 100%;
  /* Chart palette: #60a5fa has no token; gradient kept for bar chart. */
  background: linear-gradient(to top, var(--color-accent), #60a5fa);
  border-radius: var(--radius-sm) var(--radius-sm) 0 0;
  transition: all var(--transition-base);
  cursor: pointer;
}

.bar:hover {
  background: linear-gradient(
    to top,
    var(--color-accent-hover),
    var(--color-accent)
  );
}

.bar-label {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  text-align: center;
  transform: rotate(-45deg);
  white-space: nowrap;
  margin-top: var(--space-6);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: var(--grid-gap);
  margin-top: var(--section-gap);
}

.stat-card {
  background: var(--color-surface);
  border-radius: var(--radius-lg);
  padding: var(--card-padding);
  border: 1px solid var(--color-border);
}

.stat-label {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  margin-bottom: var(--space-2);
}

.stat-value {
  font-size: var(--text-3xl);
  font-weight: 700;
  color: var(--color-text);
}

.badge {
  padding: var(--space-1) var(--space-3);
  border-radius: var(--radius-full);
  font-size: var(--text-sm);
  font-weight: 500;
}

.badge.success {
  background: var(--color-success-soft);
  color: var(--color-success-text);
}

.badge.warning {
  background: var(--color-warning-soft);
  color: var(--color-warning-text);
}

.badge.danger {
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
}

.positive-change {
  color: var(--color-success);
  font-weight: 600;
}

.negative-change {
  color: var(--color-danger);
  font-weight: 600;
}

.loading {
  text-align: center;
  padding: var(--space-12);
  color: var(--color-text-muted);
}

.error {
  background: var(--color-danger-soft);
  color: var(--color-danger-text);
  padding: var(--space-4);
  border-radius: var(--radius-md);
  margin: var(--space-4) 0;
}
</style>
