<template>
  <div class="spending">
    <div class="page-header">
      <h2>{{ t("finance.title") }}</h2>
      <p>{{ t("finance.description") }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t("common.loading") }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <!-- Revenue & Financial KPIs -->
      <div class="stats-grid-finance">
        <div class="stat-card revenue-card">
          <div class="stat-label">{{ t("finance.totalRevenue") }}</div>
          <div class="stat-value">
            {{ formatCurrency(revenueMetrics.totalRevenue) }}
          </div>
          <div class="stat-change positive">
            <span class="change-icon">↑</span>
            {{ t("finance.fromOrders", { count: revenueMetrics.orderCount }) }}
          </div>
        </div>
        <div class="stat-card cost-card">
          <div class="stat-label">{{ t("finance.totalCosts") }}</div>
          <div class="stat-value">{{ formatCurrency(totalCosts) }}</div>
          <div class="stat-meta">{{ t("finance.costBreakdown") }}</div>
        </div>
        <div class="stat-card profit-card">
          <div class="stat-label">{{ t("finance.netProfit") }}</div>
          <div class="stat-value">{{ formatCurrency(netProfit) }}</div>
          <div class="stat-meta">
            {{ profitMargin }}% {{ t("finance.margin") }}
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t("finance.avgOrderValue") }}</div>
          <div class="stat-value">
            {{ formatCurrency(revenueMetrics.avgOrderValue) }}
          </div>
          <div class="stat-meta">{{ t("finance.perOrderRevenue") }}</div>
        </div>
      </div>

      <!-- Monthly Revenue vs Cost Chart -->
      <div class="card chart-card">
        <div class="card-header">
          <h3 class="card-title">{{ t("finance.revenueVsCosts.title") }}</h3>
          <div class="chart-legend">
            <span class="legend-item"
              ><span class="legend-dot revenue-color"></span
              >{{ t("finance.revenueVsCosts.revenue") }}</span
            >
            <span class="legend-item"
              ><span class="legend-dot cost-color"></span
              >{{ t("finance.revenueVsCosts.costs") }}</span
            >
          </div>
        </div>
        <div class="chart-container">
          <div class="bar-chart">
            <div class="y-axis">
              <span v-for="tick in revenueAxisTicks" :key="tick.key">{{
                tick.label
              }}</span>
            </div>
            <div class="chart-area">
              <div
                v-for="month in monthlyRevenue"
                :key="month.month"
                class="bar-group-revenue"
              >
                <div class="revenue-bars">
                  <div
                    class="revenue-bar"
                    :style="{
                      height: getRevenueBarHeight(month.revenue) + '%',
                    }"
                    :title="`Revenue: ${formatCurrency(month.revenue)}`"
                  ></div>
                  <div
                    class="cost-bar"
                    :style="{ height: getRevenueBarHeight(month.costs) + '%' }"
                    :title="`Costs: ${formatCurrency(month.costs)}`"
                  ></div>
                </div>
                <span class="bar-label">{{ translateMonth(month.month) }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Monthly Cost Flow Chart -->
      <div class="card chart-card">
        <div class="card-header">
          <h3 class="card-title">{{ t("finance.monthlyCostFlow.title") }}</h3>
          <div class="chart-legend">
            <span class="legend-item"
              ><span class="legend-dot procurement"></span
              >{{ t("finance.monthlyCostFlow.procurement") }}</span
            >
            <span class="legend-item"
              ><span class="legend-dot operational"></span
              >{{ t("finance.monthlyCostFlow.operational") }}</span
            >
            <span class="legend-item"
              ><span class="legend-dot labor"></span
              >{{ t("finance.monthlyCostFlow.labor") }}</span
            >
            <span class="legend-item"
              ><span class="legend-dot overhead"></span
              >{{ t("finance.monthlyCostFlow.overhead") }}</span
            >
          </div>
        </div>
        <div class="chart-container">
          <div class="bar-chart">
            <div class="y-axis">
              <span v-for="tick in costAxisTicks" :key="tick.key">{{
                tick.label
              }}</span>
            </div>
            <div class="chart-area">
              <div
                v-for="month in monthlySpending"
                :key="month.month"
                class="bar-group"
              >
                <div class="stacked-bar" @click="showCostDetail(month)">
                  <div
                    class="bar-segment procurement"
                    :style="{ height: getBarHeight(month.procurement) + '%' }"
                    :title="`Procurement: ${formatCurrency(month.procurement)}`"
                  ></div>
                  <div
                    class="bar-segment operational"
                    :style="{ height: getBarHeight(month.operational) + '%' }"
                    :title="`Operational: ${formatCurrency(month.operational)}`"
                  ></div>
                  <div
                    class="bar-segment labor"
                    :style="{ height: getBarHeight(month.labor) + '%' }"
                    :title="`Labor: ${formatCurrency(month.labor)}`"
                  ></div>
                  <div
                    class="bar-segment overhead"
                    :style="{ height: getBarHeight(month.overhead) + '%' }"
                    :title="`Overhead: ${formatCurrency(month.overhead)}`"
                  ></div>
                </div>
                <span class="bar-label">{{ translateMonth(month.month) }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="two-column-grid">
        <!-- Category Spending Breakdown -->
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">
              {{ t("finance.categorySpending.title") }}
            </h3>
          </div>
          <div class="category-list">
            <div
              v-for="category in categorySpending"
              :key="category.category"
              class="category-item"
            >
              <div class="category-info">
                <div class="category-name">
                  {{ translateCategory(category.category) }}
                </div>
                <div class="category-amount">
                  {{ formatCurrency(category.amount) }}
                </div>
              </div>
              <div class="category-bar-container">
                <div
                  class="category-bar"
                  :style="{ width: category.percentage + '%' }"
                ></div>
              </div>
              <div class="category-meta">
                <span class="percentage"
                  >{{ category.percentage }}%
                  {{ t("finance.categorySpending.ofTotal") }}</span
                >
                <span
                  class="change"
                  :class="{
                    positive: category.change > 0,
                    negative: category.change < 0,
                  }"
                >
                  {{ category.change > 0 ? "+" : "" }}{{ category.change }}%
                </span>
              </div>
            </div>
          </div>
        </div>

        <!-- Recent Transactions -->
        <div class="card transactions-card">
          <div class="card-header">
            <h3 class="card-title">{{ t("finance.transactions.title") }}</h3>
          </div>
          <div class="transactions-table-container">
            <table class="transactions-table">
              <thead>
                <tr>
                  <th>{{ t("finance.transactions.id") }}</th>
                  <th>{{ t("finance.transactions.description") }}</th>
                  <th>{{ t("finance.transactions.vendor") }}</th>
                  <th>{{ t("finance.transactions.date") }}</th>
                  <th class="text-right">
                    {{ t("finance.transactions.amount") }}
                  </th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="transaction in recentTransactions"
                  :key="transaction.id"
                  class="clickable-row"
                  @click="handleTransactionClick(transaction)"
                >
                  <td class="transaction-id">
                    {{ transaction.id.toString().padStart(3, "0") }}
                  </td>
                  <td class="transaction-description">
                    {{ transaction.description }}
                  </td>
                  <td class="transaction-vendor">{{ transaction.vendor }}</td>
                  <td class="transaction-date">
                    {{ formatDateShort(transaction.date) }}
                  </td>
                  <td class="transaction-amount text-right">
                    {{ formatCurrency(transaction.amount) }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <CostDetailModal
      :is-open="showCostModal"
      :cost-data="selectedCostData"
      @close="showCostModal = false"
    />
  </div>
</template>

<script>
import { ref, onMounted, watch, computed } from "vue";
import { api } from "../api";
import { useFilters } from "../composables/useFilters";
import { useI18n } from "../composables/useI18n";
import {
  formatCurrency as formatCurrencyUtil,
  fromUSD,
} from "../utils/currency";
import CostDetailModal from "../components/CostDetailModal.vue";

export default {
  name: "Spending",
  components: {
    CostDetailModal,
  },
  setup() {
    const { t, currentCurrency } = useI18n();
    const loading = ref(true);
    const error = ref(null);
    const allMonthlySpending = ref([]);
    const allCategorySpending = ref([]);
    const allTransactions = ref([]);
    const summaryData = ref({});
    const allOrders = ref([]);

    // Modal state
    const showCostModal = ref(false);
    const selectedCostData = ref(null);

    // Use shared filters
    const { selectedPeriod, getCurrentFilters } = useFilters();

    // Monthly spending chart always shows all months (not filtered)
    const monthlySpending = computed(() => {
      return allMonthlySpending.value;
    });

    // Filtered monthly spending for summary calculations only
    const filteredMonthlySpending = computed(() => {
      if (selectedPeriod.value === "all") {
        return allMonthlySpending.value;
      }

      // Extract month name from YYYY-MM format
      const monthMap = {
        "01": "Jan",
        "02": "Feb",
        "03": "Mar",
        "04": "Apr",
        "05": "May",
        "06": "Jun",
        "07": "Jul",
        "08": "Aug",
        "09": "Sep",
        10: "Oct",
        11: "Nov",
        12: "Dec",
      };
      const selectedMonth = monthMap[selectedPeriod.value.split("-")[1]];
      return allMonthlySpending.value.filter((m) => m.month === selectedMonth);
    });

    const categorySpending = computed(() => {
      return allCategorySpending.value;
    });

    const recentTransactions = computed(() => {
      if (selectedPeriod.value === "all") {
        return allTransactions.value;
      }
      // Filter transactions by selected month
      return allTransactions.value.filter((t) => {
        const transactionMonth = new Date(t.date).toISOString().slice(0, 7);
        return transactionMonth === selectedPeriod.value;
      });
    });

    const summary = computed(() => {
      // Recalculate summary based on filteredMonthlySpending (not the chart data)
      if (filteredMonthlySpending.value.length === 0) {
        return summaryData.value;
      }

      const totals = filteredMonthlySpending.value.reduce(
        (acc, month) => ({
          procurement: acc.procurement + month.procurement,
          operational: acc.operational + month.operational,
          labor: acc.labor + month.labor,
          overhead: acc.overhead + month.overhead,
        }),
        { procurement: 0, operational: 0, labor: 0, overhead: 0 },
      );

      return {
        total_procurement_cost: totals.procurement,
        total_operational_cost: totals.operational,
        total_labor_cost: totals.labor,
        total_overhead: totals.overhead,
        procurement_change: summaryData.value.procurement_change || 0,
        operational_change: summaryData.value.operational_change || 0,
        labor_change: summaryData.value.labor_change || 0,
        overhead_change: summaryData.value.overhead_change || 0,
      };
    });

    // Filtered orders based on selected period
    const filteredOrders = computed(() => {
      if (selectedPeriod.value === "all") {
        return allOrders.value;
      }

      // Filter orders by selected month
      return allOrders.value.filter((order) => {
        const orderMonth = new Date(order.order_date).toISOString().slice(0, 7);
        return orderMonth === selectedPeriod.value;
      });
    });

    // Revenue metrics from filtered orders
    const revenueMetrics = computed(() => {
      const totalRevenue = filteredOrders.value.reduce(
        (sum, order) => sum + (order.total_value || 0),
        0,
      );
      const orderCount = filteredOrders.value.length;
      const avgOrderValue = orderCount > 0 ? totalRevenue / orderCount : 0;

      return {
        totalRevenue,
        orderCount,
        avgOrderValue,
        revenueGrowth: 15.3, // Placeholder - could calculate from historical data
      };
    });

    // Total costs from summary
    const totalCosts = computed(() => {
      return (
        summary.value.total_procurement_cost +
        summary.value.total_operational_cost +
        summary.value.total_labor_cost +
        summary.value.total_overhead
      );
    });

    // Net profit
    const netProfit = computed(() => {
      return revenueMetrics.value.totalRevenue - totalCosts.value;
    });

    // Profit margin percentage
    const profitMargin = computed(() => {
      if (revenueMetrics.value.totalRevenue === 0) return 0;
      return (
        (netProfit.value / revenueMetrics.value.totalRevenue) *
        100
      ).toFixed(1);
    });

    // Monthly revenue data for chart
    const monthlyRevenue = computed(() => {
      const monthNames = [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
      ];

      // Initialize all months
      const revenueByMonth = monthNames.map((month) => ({
        month,
        revenue: 0,
        costs: 0,
      }));

      // Calculate revenue from orders
      allOrders.value.forEach((order) => {
        const orderDate = new Date(order.order_date);
        const monthIndex = orderDate.getMonth();
        if (monthIndex >= 0 && monthIndex < 12) {
          revenueByMonth[monthIndex].revenue += order.total_value || 0;
        }
      });

      // Add costs from spending data
      allMonthlySpending.value.forEach((spending) => {
        const monthIndex = monthNames.indexOf(spending.month);
        if (monthIndex >= 0) {
          revenueByMonth[monthIndex].costs =
            spending.procurement +
            spending.operational +
            spending.labor +
            spending.overhead;
        }
      });

      return revenueByMonth;
    });

    // Max value for chart scaling
    const maxRevenueValue = computed(() => {
      const maxRevenue = Math.max(
        ...monthlyRevenue.value.map((m) => m.revenue),
      );
      const maxCost = Math.max(...monthlyRevenue.value.map((m) => m.costs));
      const max = Math.max(maxRevenue, maxCost);
      return Math.ceil(max / 1000); // Return in K
    });

    const loadData = async () => {
      try {
        loading.value = true;
        const [
          summaryRes,
          monthlyRes,
          categoryRes,
          transactionsRes,
          ordersRes,
        ] = await Promise.all([
          api.getSpendingSummary(),
          api.getMonthlySpending(),
          api.getCategorySpending(),
          api.getTransactions(),
          api.getOrders(),
        ]);

        summaryData.value = summaryRes;
        allMonthlySpending.value = monthlyRes;
        allCategorySpending.value = categoryRes;
        allTransactions.value = transactionsRes;
        allOrders.value = ordersRes;
      } catch (err) {
        error.value = "Failed to load financial data: " + err.message;
      } finally {
        loading.value = false;
      }
    };

    // Watch for period filter changes
    watch([selectedPeriod], () => {
      // Data will automatically update via computed properties
    });

    const formatCurrency = (value) => {
      return formatCurrencyUtil(value, currentCurrency.value);
    };

    // Compact axis label (e.g. $1.9M, ¥281M, $750K) in the active currency.
    // Input is USD; fromUSD applies the exchange rate for JPY.
    const formatCompact = (usdValue) => {
      const symbol = currentCurrency.value === "JPY" ? "¥" : "$";
      const value = fromUSD(usdValue, currentCurrency.value);
      // Thresholds sit just below 1M / 1K so values that round up to the next
      // unit (e.g. 999,950 -> "1000.0K") are shown as "1M" instead.
      if (value >= 999950) return `${symbol}${+(value / 1e6).toFixed(1)}M`;
      if (value >= 999.5) return `${symbol}${+(value / 1e3).toFixed(1)}K`;
      return `${symbol}${Math.round(value)}`;
    };

    // Cost chart scale: the largest monthly total (sum of the stacked segments),
    // so bar heights compare months and segments stack proportionally.
    // Values stay in USD; the scale is a ratio so it is currency-independent.
    const maxMonthlyCost = computed(() => {
      const totals = monthlySpending.value.map(
        (m) =>
          (m.procurement || 0) +
          (m.operational || 0) +
          (m.labor || 0) +
          (m.overhead || 0),
      );
      return totals.length ? Math.max(...totals) : 0;
    });

    // Segment height as a percent of the tallest month; guards a max of 0
    const getBarHeight = (value) => {
      if (!maxMonthlyCost.value) return 0;
      return (value / maxMonthlyCost.value) * 100;
    };

    // Y-axis ticks, top (max) down to 0, derived from the chart max
    const buildTicks = (maxUsd, steps) =>
      Array.from({ length: steps + 1 }, (_, i) => ({
        key: `tick-${i}`,
        label: formatCompact((maxUsd * (steps - i)) / steps),
      }));

    const costAxisTicks = computed(() => buildTicks(maxMonthlyCost.value, 5));
    const revenueAxisTicks = computed(() =>
      buildTicks(maxRevenueValue.value * 1000, 4),
    );

    const getRevenueBarHeight = (value) => {
      const maxValue = maxRevenueValue.value * 1000;
      return (value / maxValue) * 100;
    };

    const formatDate = (dateString) => {
      return new Date(dateString).toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
      });
    };

    const formatDateShort = (dateString) => {
      const date = new Date(dateString);
      const month = (date.getMonth() + 1).toString().padStart(2, "0");
      const day = date.getDate().toString().padStart(2, "0");
      const year = date.getFullYear().toString().slice(-2);
      return `${month}/${day}/${year}`;
    };

    const translateMonth = (month) => {
      const monthMap = {
        Jan: t("months.jan"),
        Feb: t("months.feb"),
        Mar: t("months.mar"),
        Apr: t("months.apr"),
        May: t("months.may"),
        Jun: t("months.jun"),
        Jul: t("months.jul"),
        Aug: t("months.aug"),
        Sep: t("months.sep"),
        Oct: t("months.oct"),
        Nov: t("months.nov"),
        Dec: t("months.dec"),
      };
      return monthMap[month] || month;
    };

    const translateCategory = (category) => {
      // First try spending categories
      const spendingCategoryMap = {
        "Raw Materials": t("spendingCategories.rawMaterials"),
        Components: t("spendingCategories.components"),
        Equipment: t("spendingCategories.equipment"),
        Consumables: t("spendingCategories.consumables"),
      };

      // Then try product categories
      const productCategoryMap = {
        "Circuit Boards": t("categories.circuitBoards"),
        Sensors: t("categories.sensors"),
        Actuators: t("categories.actuators"),
        Controllers: t("categories.controllers"),
        "Power Supplies": t("categories.powerSupplies"),
      };

      return (
        spendingCategoryMap[category] ||
        productCategoryMap[category] ||
        category
      );
    };

    const handleTransactionClick = (transaction) => {
      console.log("Transaction clicked:", transaction);
      alert(
        `Transaction Details:\n\nID: ${transaction.id}\nDescription: ${transaction.description}\nVendor: ${transaction.vendor}\nDate: ${formatDateShort(transaction.date)}\nAmount: ${formatCurrency(transaction.amount)}`,
      );
    };

    const showCostDetail = (monthData) => {
      selectedCostData.value = monthData;
      showCostModal.value = true;
    };

    onMounted(loadData);

    return {
      t,
      loading,
      error,
      summary,
      monthlySpending,
      categorySpending,
      recentTransactions,
      revenueMetrics,
      totalCosts,
      netProfit,
      profitMargin,
      monthlyRevenue,
      maxRevenueValue,
      formatCurrency,
      costAxisTicks,
      revenueAxisTicks,
      getBarHeight,
      getRevenueBarHeight,
      formatDate,
      formatDateShort,
      translateMonth,
      translateCategory,
      handleTransactionClick,
      showCostModal,
      selectedCostData,
      showCostDetail,
      Math,
    };
  },
};
</script>

<style scoped>
.stat-change {
  margin-top: var(--space-3);
  font-size: var(--text-sm);
  display: flex;
  align-items: center;
  gap: var(--space-1);
}

.stat-change.positive {
  color: var(--color-success);
}

.stat-change.negative {
  color: var(--color-danger);
}

.change-icon {
  font-weight: 700;
  font-size: 1rem;
}

.chart-card {
  margin-bottom: var(--section-gap);
}

.chart-legend {
  display: flex;
  gap: var(--space-6);
  font-size: var(--text-sm);
}

.legend-item {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  color: var(--color-text-muted);
}

.legend-dot {
  width: 12px;
  height: 12px;
  border-radius: 3px;
}

/* Chart series palette: intentionally hardcoded, shared by legend dots and bars. */
.legend-dot.procurement {
  background: #3b82f6;
}
.legend-dot.operational {
  background: #8b5cf6;
}
.legend-dot.labor {
  background: #10b981;
}
.legend-dot.overhead {
  background: #f59e0b;
}
.legend-dot.revenue-color {
  background: #0f172a;
}
.legend-dot.cost-color {
  background: #ef4444;
}

.stats-grid-finance {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--grid-gap);
  margin-bottom: var(--section-gap);
}

.revenue-card {
  border-left: 4px solid var(--color-text);
}

.cost-card {
  border-left: 4px solid var(--color-danger);
}

.profit-card {
  border-left: 4px solid var(--color-accent);
}

.stat-meta {
  margin-top: var(--space-2);
  font-size: 0.813rem;
  color: var(--color-text-muted);
}

.bar-group-revenue {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  height: 100%;
}

.revenue-bars {
  width: 100%;
  max-width: 80px;
  display: flex;
  gap: var(--space-2);
  justify-content: center;
  align-items: flex-end;
  height: 100%;
  padding-bottom: var(--space-8);
}

.revenue-bar,
.cost-bar {
  width: 50%;
  max-width: 30px;
  border-radius: var(--radius-sm) var(--radius-sm) 0 0;
  transition: all var(--transition-base);
  cursor: pointer;
  min-height: 4px;
}

.revenue-bar {
  background: var(--color-text);
}

.cost-bar {
  background: var(--color-danger);
}

.revenue-bar:hover,
.cost-bar:hover {
  opacity: 0.8;
  transform: scaleY(1.05);
}

.chart-container {
  padding: var(--space-6) 0;
}

.bar-chart {
  display: flex;
  gap: var(--space-6);
  height: 350px;
}

.y-axis {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding-right: var(--space-4);
  font-size: var(--text-xs);
  color: var(--color-text-subtle);
  border-right: 1px solid var(--color-border);
}

.chart-area {
  flex: 1;
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  gap: var(--space-2);
}

.bar-group {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  height: 100%;
}

.stacked-bar {
  width: 100%;
  max-width: 60px;
  display: flex;
  flex-direction: column-reverse;
  align-items: stretch;
  height: 100%;
  padding-bottom: var(--space-8);
  cursor: pointer;
  transition: opacity var(--transition-base);
}

.stacked-bar:hover {
  opacity: 0.85;
}

.bar-segment {
  width: 100%;
  transition: all var(--transition-base);
  cursor: pointer;
  display: block;
}

.bar-segment:first-child {
  border-radius: 0 0 var(--radius-sm) var(--radius-sm);
}

.bar-segment:last-child {
  border-radius: var(--radius-sm) var(--radius-sm) 0 0;
}

/* Chart series palette (matches legend dots above). */
.bar-segment.procurement {
  background: #3b82f6;
}
.bar-segment.operational {
  background: #8b5cf6;
}
.bar-segment.labor {
  background: #10b981;
}
.bar-segment.overhead {
  background: #f59e0b;
}

.bar-segment:hover {
  opacity: 0.8;
}

.bar-label {
  margin-top: var(--space-2);
  font-size: var(--text-xs);
  font-weight: 600;
  color: var(--color-text-muted);
}

.two-column-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(450px, 1fr));
  gap: var(--grid-gap);
}

.category-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
}

.category-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.category-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.category-name {
  font-weight: 600;
  color: var(--color-text);
}

.category-amount {
  font-weight: 700;
  color: var(--color-accent);
  font-size: var(--text-lg);
}

.category-bar-container {
  width: 100%;
  height: 8px;
  background: var(--color-surface-muted);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.category-bar {
  height: 100%;
  background: linear-gradient(
    90deg,
    var(--color-accent) 0%,
    var(--color-accent-hover) 100%
  );
  border-radius: var(--radius-sm);
  transition: width 0.6s ease;
}

.category-meta {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
}

.percentage {
  color: var(--color-text-muted);
}

.change {
  font-weight: 600;
}

.change.positive {
  color: var(--color-success);
}

.change.negative {
  color: var(--color-danger);
}

.transactions-card {
  display: flex;
  flex-direction: column;
}

.transactions-table-container {
  overflow-y: auto;
  max-height: 400px;
}

.transactions-table {
  width: 100%;
  border-collapse: collapse;
}

.transactions-table thead {
  position: sticky;
  top: 0;
  background: var(--color-bg);
  z-index: 1;
}

.transactions-table th {
  text-align: left;
  padding: var(--space-3);
  font-weight: 600;
  color: var(--color-text-body);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  border-bottom: 1px solid var(--color-border);
}

.transactions-table th.text-right {
  text-align: right;
}

.transactions-table td {
  padding: var(--space-3) var(--space-3);
  border-bottom: 1px solid var(--color-surface-muted);
  font-size: var(--text-sm);
}

.transactions-table tbody tr {
  cursor: pointer;
  transition: background-color var(--transition-fast);
}

.transactions-table tbody tr:hover {
  background: var(--color-bg);
}

.transactions-table tbody tr.clickable-row:hover {
  background: var(--color-accent-soft);
}

.transactions-table tbody tr:focus-visible {
  outline: none;
  box-shadow: inset var(--focus-ring);
}

.transaction-id {
  color: var(--color-text-muted);
  font-weight: 500;
  font-family: "Monaco", "Courier New", monospace;
  font-size: 0.813rem;
}

.transaction-description {
  color: var(--color-text);
  font-weight: 500;
}

.transaction-vendor {
  color: var(--color-text-muted);
}

.transaction-date {
  color: var(--color-text-muted);
  font-size: 0.813rem;
}

.transaction-amount {
  font-weight: 700;
  color: var(--color-text);
}

.text-right {
  text-align: right;
}
</style>
