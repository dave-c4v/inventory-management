<template>
  <div
    ref="rootRef"
    class="profile-menu"
    @focusout="handleFocusOut"
    @keydown.esc="handleEscape"
  >
    <button
      ref="triggerRef"
      type="button"
      class="profile-button"
      :aria-expanded="isDropdownOpen"
      aria-controls="profile-menu-panel"
      :aria-label="`${t('profile.accountMenu')}: ${currentUser.name}`"
      @click="toggleDropdown"
    >
      <div class="avatar">
        {{ getInitials(currentUser.name) }}
      </div>
      <span class="profile-name">{{ currentUser.name }}</span>
      <svg
        class="chevron"
        :class="{ 'chevron-open': isDropdownOpen }"
        width="16"
        height="16"
        viewBox="0 0 16 16"
        fill="none"
      >
        <path
          d="M4 6L8 10L12 6"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
        />
      </svg>
    </button>

    <!-- Plain disclosure: real buttons that act on click, so Enter/Space work natively -->
    <div v-if="isDropdownOpen" id="profile-menu-panel" class="dropdown-menu">
      <div class="dropdown-header">
        <div class="avatar-large">
          {{ getInitials(currentUser.name) }}
        </div>
        <div class="user-info">
          <div class="user-name">{{ currentUser.name }}</div>
          <div class="user-email">{{ currentUser.email }}</div>
        </div>
      </div>

      <div class="dropdown-divider"></div>

      <button type="button" class="dropdown-item" @click="showProfileDetails">
        <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
          <path
            d="M9 9C10.6569 9 12 7.65685 12 6C12 4.34315 10.6569 3 9 3C7.34315 3 6 4.34315 6 6C6 7.65685 7.34315 9 9 9Z"
            stroke="currentColor"
            stroke-width="1.5"
          />
          <path
            d="M15 15C15 12.7909 12.3137 11 9 11C5.68629 11 3 12.7909 3 15"
            stroke="currentColor"
            stroke-width="1.5"
            stroke-linecap="round"
          />
        </svg>
        {{ t("profile.profileDetails") }}
      </button>

      <button type="button" class="dropdown-item" @click="showTasks">
        <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
          <path
            d="M15 3H3C2.44772 3 2 3.44772 2 4V14C2 14.5523 2.44772 15 3 15H15C15.5523 15 16 14.5523 16 14V4C16 3.44772 15.5523 3 15 3Z"
            stroke="currentColor"
            stroke-width="1.5"
          />
          <path
            d="M6 7L8 9L12 5"
            stroke="currentColor"
            stroke-width="1.5"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
        {{ t("profile.myTasks") }}
        <span v-if="pendingTaskCount > 0" class="task-badge">{{
          pendingTaskCount
        }}</span>
      </button>

      <div class="dropdown-divider"></div>

      <button type="button" class="dropdown-item logout" @click="handleLogout">
        <svg width="18" height="18" viewBox="0 0 18 18" fill="none">
          <path
            d="M7 15H4C3.44772 15 3 14.5523 3 14V4C3 3.44772 3.44772 3 4 3H7"
            stroke="currentColor"
            stroke-width="1.5"
            stroke-linecap="round"
          />
          <path
            d="M11 12L15 9M15 9L11 6M15 9H7"
            stroke="currentColor"
            stroke-width="1.5"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
        {{ t("profile.logout") }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick } from "vue";
import { useAuth } from "../composables/useAuth";
import { useI18n } from "../composables/useI18n";

const { currentUser, logout, getInitials } = useAuth();
const { t } = useI18n();

const isDropdownOpen = ref(false);
const rootRef = ref(null);
const triggerRef = ref(null);
const emit = defineEmits(["show-profile-details", "show-tasks"]);

const pendingTaskCount = computed(() => {
  return currentUser.value.tasks.filter((task) => task.status === "pending")
    .length;
});

const toggleDropdown = () => {
  isDropdownOpen.value = !isDropdownOpen.value;
};

const handleEscape = () => {
  if (!isDropdownOpen.value) return;
  isDropdownOpen.value = false;
  nextTick(() => triggerRef.value?.focus());
};

// Close when focus leaves the whole menu (Tab / Shift+Tab out). A null relatedTarget is
// ignored on purpose: Safari and Firefox on macOS do not focus buttons on mouse click, so
// focusout from the trigger would otherwise close the menu before the item's click fires.
// Mouse dismissal is covered by the outside-click listener below.
const handleFocusOut = (event) => {
  const next = event.relatedTarget;
  if (next && !rootRef.value?.contains(next)) {
    isDropdownOpen.value = false;
  }
};

const handleOutsideClick = (event) => {
  if (isDropdownOpen.value && !rootRef.value?.contains(event.target)) {
    isDropdownOpen.value = false;
  }
};

onMounted(() => document.addEventListener("click", handleOutsideClick));
onBeforeUnmount(() =>
  document.removeEventListener("click", handleOutsideClick),
);

const showProfileDetails = () => {
  isDropdownOpen.value = false;
  emit("show-profile-details");
};

const showTasks = () => {
  isDropdownOpen.value = false;
  emit("show-tasks");
};

const handleLogout = () => {
  isDropdownOpen.value = false;
  logout();
};
</script>

<style scoped>
.profile-menu {
  position: relative;
}

/* Trigger sits in the dark sidebar footer */
.profile-button {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  height: 44px;
  padding: 0 var(--space-2);
  background: var(--sidebar-item-hover);
  border: 1px solid var(--sidebar-border);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast);
  font-family: inherit;
  text-align: left;
}

.profile-button:hover {
  background: var(--sidebar-item-active-bg);
}

.profile-button:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.avatar {
  width: 32px;
  height: 32px;
  border-radius: var(--radius-full);
  background: var(--color-accent);
  color: var(--color-on-accent);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: var(--weight-semibold);
  font-size: var(--text-xs);
  letter-spacing: 0.025em;
  flex-shrink: 0;
}

.profile-name {
  flex: 1;
  min-width: 0;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  color: var(--sidebar-item-active-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.chevron {
  color: var(--sidebar-text-muted);
  /* The menu opens upward, so the closed chevron points up and flips down when open */
  transform: rotate(180deg);
  transition: transform var(--transition-base);
  flex-shrink: 0;
}

.chevron-open {
  transform: none;
}

/* Icons-only rail: avatar only. .is-rail is set by AppSidebar whenever it shows icons only
   (desktop collapsed, or tablet not expanded), so no media query is needed here. */
:global(.app-sidebar.is-rail) .profile-button {
  justify-content: center;
  padding: 0;
  gap: 0;
}

:global(.app-sidebar.is-rail) .profile-name,
:global(.app-sidebar.is-rail) .chevron {
  display: none;
}

/* Opens UPWARD: the trigger is pinned to the bottom of the viewport in the sidebar footer, so a
   downward menu would be clipped. It is anchored to the left edge (not right) so it extends into
   the page area when the sidebar is a rail, and max-width keeps it inside narrow viewports. */
.dropdown-menu {
  position: absolute;
  bottom: calc(100% + var(--space-2));
  left: 0;
  min-width: 260px;
  max-width: calc(100vw - var(--space-8));
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
  z-index: var(--z-dropdown);
  overflow: hidden;
}

.dropdown-header {
  padding: var(--space-4);
  display: flex;
  gap: var(--space-3);
  align-items: center;
  background: var(--color-bg);
}

.avatar-large {
  width: 48px;
  height: 48px;
  border-radius: var(--radius-full);
  background: var(--color-accent);
  color: var(--color-on-accent);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: var(--weight-bold);
  font-size: var(--text-base);
  letter-spacing: 0.025em;
  flex-shrink: 0;
}

.user-info {
  flex: 1;
  min-width: 0;
}

.user-name {
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  font-size: var(--text-base);
  margin-bottom: var(--space-1);
}

.user-email {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dropdown-divider {
  height: 1px;
  background: var(--color-border);
  margin: var(--space-2) 0;
}

.dropdown-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-4);
  background: none;
  border: none;
  text-align: left;
  cursor: pointer;
  transition: background-color var(--transition-fast);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  color: var(--color-text-body);
}

.dropdown-item:hover {
  background: var(--color-surface-muted);
}

.dropdown-item svg {
  color: var(--color-text-muted);
  flex-shrink: 0;
}

.dropdown-item.logout,
.dropdown-item.logout svg {
  color: var(--color-danger);
}

.dropdown-item.logout:hover {
  background: var(--color-danger-soft);
}

.task-badge {
  margin-left: auto;
  background: var(--color-accent);
  color: var(--color-on-accent);
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  padding: 0 var(--space-2);
  border-radius: var(--radius-full);
  min-width: 20px;
  text-align: center;
}

@media (prefers-reduced-motion: reduce) {
  .chevron,
  .profile-button,
  .dropdown-item {
    transition: none;
  }
}
</style>
