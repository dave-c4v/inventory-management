<template>
  <div
    ref="rootRef"
    class="language-switcher"
    @focusout="handleFocusOut"
    @keydown.esc="handleEscape"
  >
    <button
      ref="triggerRef"
      type="button"
      class="language-button"
      :aria-expanded="isDropdownOpen"
      aria-controls="language-menu"
      :aria-label="`${t('language.selectLanguage')}: ${localeName}`"
      @click="toggleDropdown"
    >
      <svg
        width="20"
        height="20"
        viewBox="0 0 20 20"
        fill="none"
        class="globe-icon"
      >
        <circle
          cx="10"
          cy="10"
          r="7.5"
          stroke="currentColor"
          stroke-width="1.5"
        />
        <path d="M3 10H17" stroke="currentColor" stroke-width="1.5" />
        <path
          d="M10 3C10 3 7.5 5.5 7.5 10C7.5 14.5 10 17 10 17"
          stroke="currentColor"
          stroke-width="1.5"
        />
        <path
          d="M10 3C10 3 12.5 5.5 12.5 10C12.5 14.5 10 17 10 17"
          stroke="currentColor"
          stroke-width="1.5"
        />
      </svg>
      <span class="language-label">{{ localeName }}</span>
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
    <div v-if="isDropdownOpen" id="language-menu" class="dropdown-menu">
      <button
        v-for="locale in availableLocales"
        :key="locale"
        type="button"
        class="dropdown-item"
        :class="{ active: currentLocale === locale }"
        :aria-current="currentLocale === locale ? 'true' : undefined"
        @click="selectLanguage(locale)"
      >
        <span class="language-name">{{ getLanguageName(locale) }}</span>
        <svg
          v-if="currentLocale === locale"
          width="18"
          height="18"
          viewBox="0 0 18 18"
          fill="none"
          class="check-icon"
        >
          <path
            d="M4 9L7.5 12.5L14 6"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, nextTick } from "vue";
import { useI18n } from "../composables/useI18n";

const { t, currentLocale, setLocale, availableLocales, localeName } = useI18n();

const isDropdownOpen = ref(false);
const rootRef = ref(null);
const triggerRef = ref(null);

const languageNames = {
  en: "English",
  ja: "日本語",
};

const getLanguageName = (locale) => {
  return languageNames[locale] || locale;
};

const toggleDropdown = () => {
  isDropdownOpen.value = !isDropdownOpen.value;
};

const closeAndRestoreFocus = () => {
  isDropdownOpen.value = false;
  nextTick(() => triggerRef.value?.focus());
};

const handleEscape = () => {
  if (isDropdownOpen.value) closeAndRestoreFocus();
};

// Close when focus leaves the whole switcher (Tab / Shift+Tab out). A null relatedTarget is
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

const selectLanguage = (locale) => {
  setLocale(locale);
  // Return focus to the trigger so keyboard users keep their place after the menu unmounts
  closeAndRestoreFocus();
};
</script>

<style scoped>
.language-switcher {
  position: relative;
}

/* Trigger sits in the dark sidebar footer */
.language-button {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  width: 100%;
  height: 40px;
  padding: 0 var(--space-3);
  background: none;
  border: 1px solid var(--sidebar-border);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    color var(--transition-fast);
  font-family: inherit;
  font-size: var(--text-sm);
  color: var(--sidebar-text);
  text-align: left;
}

.language-button:hover {
  background: var(--sidebar-item-hover);
  color: var(--sidebar-item-active-text);
}

.language-button:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.globe-icon {
  flex-shrink: 0;
}

.language-label {
  flex: 1;
  font-weight: var(--weight-medium);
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

/* Icons-only rail: globe icon only. .is-rail is set by AppSidebar whenever it shows icons only
   (desktop collapsed, or tablet not expanded), so no media query is needed here. */
:global(.app-sidebar.is-rail) .language-button {
  justify-content: center;
  padding: 0;
  gap: 0;
}

:global(.app-sidebar.is-rail) .language-label,
:global(.app-sidebar.is-rail) .chevron {
  display: none;
}

/* Opens UPWARD: the trigger is pinned to the bottom of the viewport in the sidebar footer, so a
   downward menu would be clipped. Anchored left so it extends into the page area when the
   sidebar is a rail, and max-width keeps it inside narrow viewports. */
.dropdown-menu {
  position: absolute;
  bottom: calc(100% + var(--space-2));
  left: 0;
  min-width: 160px;
  max-width: calc(100vw - var(--space-8));
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
  z-index: var(--z-dropdown);
  overflow: hidden;
}

.dropdown-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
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

.dropdown-item.active {
  background: var(--color-accent-soft);
  color: var(--color-accent);
}

.language-name {
  flex: 1;
}

.check-icon {
  color: var(--color-accent);
  flex-shrink: 0;
}

@media (prefers-reduced-motion: reduce) {
  .chevron,
  .language-button,
  .dropdown-item {
    transition: none;
  }
}
</style>
