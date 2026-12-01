<template>
  <!-- Three tiers (CSS media queries set the layout; JS only tracks the active tier):
       - Desktop (>= 1024px): sticky grid column that sizes itself, so App.vue never needs the
         collapsed state. `is-collapsed` (saved preference) only drives the column width here.
       - Tablet (768-1023px): sticky column fixed at the rail width; `is-expanded` floats the
         aside over the content as a temporary overlay.
       - Phone (< 768px): display: contents, and the aside becomes an off-canvas drawer.
       The overlay element is the scrim for both the phone drawer and the tablet expansion. -->
  <div
    class="sidebar-wrap"
    :class="{
      'is-collapsed': collapsed,
      'is-open': open,
      'is-expanded': tabletExpanded,
    }"
  >
    <div
      class="sidebar-overlay"
      @click="onOverlayClick"
      aria-hidden="true"
    ></div>

    <!-- .is-rail is the single "icons only" state class (desktop collapsed, or tablet and not
         expanded). Footer components key their compact styles off it. -->
    <aside class="sidebar app-sidebar" :class="{ 'is-rail': isRail }">
      <div class="sidebar-header">
        <div class="brand">
          <span class="brand-mark" aria-hidden="true">CC</span>
          <span class="brand-text">
            <span class="brand-name">{{ t("nav.companyName") }}</span>
            <span class="brand-subtitle">{{ t("nav.subtitle") }}</span>
          </span>
        </div>
        <!-- Drawer-only close button -->
        <button
          type="button"
          class="icon-btn drawer-close"
          :aria-label="t('nav.closeMenu')"
          @click="close"
        >
          <svg
            viewBox="0 0 24 24"
            width="20"
            height="20"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            aria-hidden="true"
          >
            <path d="M6 6l12 12M18 6L6 18" />
          </svg>
        </button>
      </div>

      <nav class="sidebar-nav" :aria-label="t('nav.mainNavigation')">
        <ul class="nav-list">
          <li v-for="item in navItems" :key="item.to">
            <!-- "/" matches every route as a prefix, so .is-exact limits it to
                 router-link-exact-active and Overview is not lit on every page -->
            <router-link
              :to="item.to"
              class="nav-item"
              :class="{ 'is-exact': item.to === '/' }"
              :title="isRail ? t(item.labelKey) : null"
              :aria-label="isRail ? t(item.labelKey) : null"
            >
              <svg
                class="nav-icon"
                viewBox="0 0 24 24"
                width="20"
                height="20"
                fill="none"
                stroke="currentColor"
                stroke-width="1.75"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path :d="item.icon" />
              </svg>
              <span class="nav-label">{{ t(item.labelKey) }}</span>
            </router-link>
          </li>
        </ul>
      </nav>

      <div class="sidebar-footer">
        <LanguageSwitcher />
        <ProfileMenu
          @show-profile-details="$emit('show-profile-details')"
          @show-tasks="$emit('show-tasks')"
        />

        <!-- Desktop: persisted collapse. Tablet: temporary overlay expand. Hidden on phones. -->
        <button
          type="button"
          class="nav-item collapse-toggle"
          :aria-label="
            isRail ? t('nav.expandSidebar') : t('nav.collapseSidebar')
          "
          :aria-expanded="String(!isRail)"
          :title="isRail ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
          @click="toggleCollapsed"
        >
          <svg
            class="nav-icon collapse-icon"
            viewBox="0 0 24 24"
            width="20"
            height="20"
            fill="none"
            stroke="currentColor"
            stroke-width="1.75"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M15 6l-6 6 6 6" />
          </svg>
          <span class="nav-label">{{
            isRail ? t("nav.expandSidebar") : t("nav.collapseSidebar")
          }}</span>
        </button>
      </div>
    </aside>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from "vue";
import { useRoute } from "vue-router";
import { useI18n } from "../composables/useI18n";
import LanguageSwitcher from "./LanguageSwitcher.vue";
import ProfileMenu from "./ProfileMenu.vue";

const STORAGE_KEY = "sidebar-collapsed";

// Tier breakpoints. Keep in sync with the media queries in <style> (and App.vue / FilterBar.vue).
const DESKTOP_QUERY = "(min-width: 1024px)";
const TABLET_QUERY = "(min-width: 768px) and (max-width: 1023px)";

// Icon paths are drawn on a 24x24 grid (stroke, currentColor)
const navItems = [
  {
    to: "/",
    labelKey: "nav.overview",
    icon: "M4 4h7v7H4z M13 4h7v7h-7z M13 13h7v7h-7z M4 13h7v7H4z",
  },
  {
    to: "/inventory",
    labelKey: "nav.inventory",
    icon: "M21 8l-9-5-9 5v8l9 5 9-5V8z M3 8l9 5 9-5 M12 13v8",
  },
  {
    to: "/orders",
    labelKey: "nav.orders",
    icon: "M9 4h6a1 1 0 011 1v1H8V5a1 1 0 011-1z M8 6H6a1 1 0 00-1 1v13a1 1 0 001 1h12a1 1 0 001-1V7a1 1 0 00-1-1h-2 M9 12h6 M9 16h6",
  },
  {
    to: "/backlog",
    labelKey: "nav.backlog",
    icon: "M12 7v5l3 3 M21 12a9 9 0 11-18 0 9 9 0 0118 0z",
  },
  {
    to: "/spending",
    labelKey: "nav.finance",
    icon: "M3 7a2 2 0 012-2h13v3 M3 7v11a2 2 0 002 2h14a1 1 0 001-1v-9a1 1 0 00-1-1H5a2 2 0 01-2-2z M16 14h.01",
  },
  {
    to: "/demand",
    labelKey: "nav.demandForecast",
    icon: "M3 17l6-6 4 4 8-8 M15 7h6v6",
  },
  {
    to: "/reports",
    labelKey: "nav.reports",
    icon: "M5 20v-9 M12 20V4 M19 20v-6",
  },
];

export default {
  name: "AppSidebar",
  components: { LanguageSwitcher, ProfileMenu },
  props: {
    // Mobile drawer state, bound with v-model:open from App.vue
    open: { type: Boolean, default: false },
  },
  emits: ["update:open", "show-profile-details", "show-tasks"],
  setup(props, { emit }) {
    const { t } = useI18n();
    const route = useRoute();

    // Tier logic: CSS media queries own the layout (so first paint never flashes). matchMedia is
    // used only to know which tier is active, so the footer toggle can choose between a persisted
    // collapse (desktop) and a temporary overlay (tablet). Phones use the drawer; no toggle.
    const desktopMql = window.matchMedia(DESKTOP_QUERY);
    const tabletMql = window.matchMedia(TABLET_QUERY);
    const getTier = () =>
      desktopMql.matches ? "desktop" : tabletMql.matches ? "tablet" : "phone";
    const tier = ref(getTier());

    const readCollapsed = () => {
      try {
        return localStorage.getItem(STORAGE_KEY) === "1";
      } catch (e) {
        return false;
      }
    };
    // The saved preference belongs to the desktop tier only. Tablet always starts as a rail
    // regardless of it (a desktop "expanded" choice would eat tablet width), so it is neither read
    // nor written outside desktop. It is read when desktop becomes active.
    const collapsed = ref(tier.value === "desktop" ? readCollapsed() : false);

    // Tablet overlay state. Expanding overlays the content instead of widening the in-flow column,
    // so the page does not reflow (and charts/tables do not re-measure) on every toggle.
    const expanded = ref(false);
    const tabletExpanded = computed(
      () => tier.value === "tablet" && expanded.value,
    );

    // True whenever the sidebar shows icons only
    const isRail = computed(() => {
      if (tier.value === "desktop") return collapsed.value;
      if (tier.value === "tablet") return !expanded.value;
      return false;
    });

    const toggleCollapsed = () => {
      if (tier.value === "tablet") {
        expanded.value = !expanded.value;
        return;
      }
      if (tier.value !== "desktop") return;
      collapsed.value = !collapsed.value;
      try {
        localStorage.setItem(STORAGE_KEY, collapsed.value ? "1" : "0");
      } catch (e) {
        // Storage unavailable: the toggle still works for this session
      }
    };

    const close = () => emit("update:open", false);

    // Scrim click: closes the phone drawer and the tablet overlay (only one is visible at a time)
    const onOverlayClick = () => {
      close();
      expanded.value = false;
    };

    const onKeydown = (e) => {
      if (e.key !== "Escape") return;
      if (props.open) close();
      expanded.value = false;
    };

    const onTierChange = () => {
      const next = getTier();
      // Leaving the tablet range always collapses the overlay
      if (next !== "tablet") expanded.value = false;
      if (next === "desktop" && tier.value !== "desktop")
        collapsed.value = readCollapsed();
      tier.value = next;
    };

    // Close the drawer / tablet overlay on any navigation
    watch(
      () => route.fullPath,
      () => {
        close();
        expanded.value = false;
      },
    );

    onMounted(() => {
      document.addEventListener("keydown", onKeydown);
      desktopMql.addEventListener("change", onTierChange);
      tabletMql.addEventListener("change", onTierChange);
    });
    onBeforeUnmount(() => {
      document.removeEventListener("keydown", onKeydown);
      desktopMql.removeEventListener("change", onTierChange);
      tabletMql.removeEventListener("change", onTierChange);
    });

    return {
      t,
      navItems,
      collapsed,
      isRail,
      tabletExpanded,
      toggleCollapsed,
      close,
      onOverlayClick,
    };
  },
};
</script>

<style scoped>
/* ---- Base / desktop (>= 1024px): sticky column, collapsible ----
   Tablet and phone override this below. The saved preference reaches CSS as .is-collapsed. */
.sidebar-wrap {
  position: sticky;
  top: 0;
  height: 100vh;
  width: var(--sidebar-width);
  /* Above page content so footer dropdowns can overflow into it */
  z-index: var(--z-sidebar);
  transition: width var(--transition-base);
}

.sidebar-wrap.is-collapsed {
  width: var(--sidebar-width-collapsed);
}

.sidebar {
  display: flex;
  flex-direction: column;
  height: 100%;
  width: 100%;
  background: var(--sidebar-bg);
  color: var(--sidebar-text);
  border-right: 1px solid var(--sidebar-border);
}

.sidebar-overlay,
.drawer-close {
  display: none;
}

.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  height: var(--topbar-height);
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--sidebar-border);
  flex-shrink: 0;
}

.brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-width: 0;
}

/* Monogram: shown only in the collapsed rail */
.brand-mark {
  display: none;
  width: 36px;
  height: 36px;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-md);
  background: var(--color-accent);
  color: var(--color-on-accent);
  font-size: var(--text-sm);
  font-weight: var(--weight-bold);
  letter-spacing: 0.02em;
  flex-shrink: 0;
}

.brand-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.brand-name {
  color: var(--sidebar-item-active-text);
  font-size: var(--text-lg);
  font-weight: var(--weight-bold);
  letter-spacing: var(--tracking-tight);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-subtitle {
  color: var(--sidebar-text-muted);
  font-size: var(--text-xs);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-nav {
  flex: 1;
  min-height: 0;
  /* Nav scrolls on short screens; the footer stays pinned */
  overflow-y: auto;
  padding: var(--space-4) var(--space-3);
}

.nav-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  height: 40px;
  padding: 0 var(--space-3);
  border: none;
  border-radius: var(--radius-md);
  background: none;
  color: var(--sidebar-text);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  text-decoration: none;
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    color var(--transition-fast);
}

.nav-item:hover {
  background: var(--sidebar-item-hover);
  color: var(--sidebar-item-active-text);
}

.nav-item.router-link-active:not(.is-exact),
.nav-item.router-link-exact-active {
  background: var(--sidebar-item-active-bg);
  color: var(--sidebar-item-active-text);
}

/* Accent bar on the active item, flush with the sidebar edge */
.nav-item.router-link-active:not(.is-exact)::before,
.nav-item.router-link-exact-active::before {
  content: "";
  position: absolute;
  left: calc(var(--space-3) * -1);
  top: 8px;
  bottom: 8px;
  width: 3px;
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  background: var(--sidebar-active-indicator);
}

.nav-item:focus-visible,
.icon-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.nav-icon {
  flex-shrink: 0;
}

.nav-label {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--sidebar-border);
  flex-shrink: 0;
}

.collapse-icon {
  transition: transform var(--transition-base);
}

.is-rail .collapse-icon {
  transform: rotate(180deg);
}

.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border: none;
  border-radius: var(--radius-md);
  background: none;
  color: var(--sidebar-text);
  cursor: pointer;
}

.icon-btn:hover {
  background: var(--sidebar-item-hover);
}

/* Rail (icons only), driven by .is-rail on the aside: desktop collapsed, or tablet not expanded.
   Not applied on phones, where the drawer is always expanded. ProfileMenu and LanguageSwitcher
   hide their own labels under :global(.app-sidebar.is-rail). */
@media (min-width: 768px) {
  .is-rail .brand-text,
  .is-rail .nav-label {
    display: none;
  }

  .is-rail .brand-mark {
    display: inline-flex;
  }

  .is-rail .sidebar-header {
    justify-content: center;
    padding: 0;
  }

  .is-rail .nav-item {
    justify-content: center;
    padding: 0;
  }
}

/* ---- Tablet (768-1023px): icons-only rail in the layout, expandable as an overlay ----
   The column stays at the rail width and ignores the saved desktop preference (.is-collapsed):
   that choice was made on a wide screen, and honoring "expanded" here would take 248px from a
   narrow viewport. The expanded sidebar floats over the content (absolute inside the sticky
   wrapper) instead of widening the column, so the content never reflows when it is toggled. */
@media (min-width: 768px) and (max-width: 1023px) {
  .sidebar-wrap,
  .sidebar-wrap.is-collapsed {
    width: var(--sidebar-width-collapsed);
  }

  .sidebar {
    position: absolute;
    top: 0;
    left: 0;
    height: 100%;
    /* 100% of the rail-width wrapper; widens to the full width when expanded */
    width: 100%;
    /* The sticky wrapper is a stacking context, so the scrim (--z-overlay) and this aside are
       compared inside it. Without an explicit z-index the positioned scrim would paint over the
       expanded sidebar and swallow its clicks. */
    z-index: var(--z-sidebar);
    transition:
      width var(--transition-base),
      box-shadow var(--transition-base);
  }

  .is-expanded .sidebar {
    width: var(--sidebar-width);
    box-shadow: var(--shadow-lg);
  }

  /* Scrim sits under the sidebar (--z-overlay < --z-sidebar) and over the page */
  .sidebar-overlay {
    display: block;
    position: fixed;
    inset: 0;
    z-index: var(--z-overlay);
    background: rgba(15, 23, 42, 0.5);
    opacity: 0;
    pointer-events: none;
    transition: opacity var(--transition-base);
  }

  .is-expanded .sidebar-overlay {
    opacity: 1;
    pointer-events: auto;
  }
}

/* ---- Phone (< 768px): off-canvas drawer ----
   A 72px rail would take about 20% of a 375px screen, so the sidebar leaves the grid and slides
   over the page from the hamburger button in App.vue's top bar. */
@media (max-width: 767px) {
  .sidebar-wrap {
    display: contents;
  }

  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: min(var(--sidebar-width), 85vw);
    height: auto;
    z-index: var(--z-sidebar);
    transform: translateX(-100%);
    /* Hides off-screen links from the tab order once the slide-out finishes */
    visibility: hidden;
    transition:
      transform var(--transition-base),
      visibility 0s linear 200ms;
  }

  .is-open .sidebar {
    transform: translateX(0);
    visibility: visible;
    transition:
      transform var(--transition-base),
      visibility 0s;
    box-shadow: var(--shadow-lg);
  }

  .sidebar-overlay {
    display: block;
    position: fixed;
    inset: 0;
    z-index: var(--z-overlay);
    background: rgba(15, 23, 42, 0.5);
    opacity: 0;
    pointer-events: none;
    transition: opacity var(--transition-base);
  }

  .is-open .sidebar-overlay {
    opacity: 1;
    pointer-events: auto;
  }

  .drawer-close {
    display: inline-flex;
  }

  /* Collapse/expand is a desktop and tablet concept */
  .collapse-toggle {
    display: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  /* Also covers the tablet overlay expand (width, shadow, scrim fade) */
  .sidebar-wrap,
  .sidebar,
  .sidebar-overlay,
  .collapse-icon,
  .nav-item {
    transition: none;
  }
}
</style>
