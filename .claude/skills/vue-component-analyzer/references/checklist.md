# Vue 3 review checklist: what the scanner can't see

These patterns need someone to read and understand the code. Each entry says what to look for, why it matters, and the usual fix. Judge each one against the real data sizes and render frequency before reporting it.

## Contents

1. Reactivity and rendering cost
2. Data loading
3. Component weight and loading
4. Correctness traps that look like style issues
5. Reuse patterns
6. Structure

---

## 1. Reactivity and rendering cost

**Expensive work in a template method instead of a computed.**
Look for `{{ getTotal() }}` or `v-for="x in getFiltered()"` where the function filters, sorts or reduces data. Methods re-run on every render of the component, including renders triggered by unrelated state such as a tooltip opening. A computed caches until its own dependencies change.
Fix: turn it into a `computed`. For per-row calls with arguments, precompute a lookup map in a computed and index into it.

**A chain of computeds that redoes the same filtering.**
Several computeds that each start from the raw list and re-apply the same filters (`filteredOrders`, `filteredOrdersTotal`, `filteredOrdersByMonth`, each filtering again). Every filter change pays for the filtering N times.
Fix: filter once in a base computed, then derive the others from it.

**A watcher that sets state that could be computed.**
`watch(a, () => { b.value = f(a.value) })`. It's an extra render cycle, and `b` can go stale if the watcher misses a source.
Fix: `const b = computed(() => f(a.value))`.

**Deep reactivity on large, read-only API payloads.**
`ref(bigArrayFromApi)` makes every nested object reactive. That's fine for hundreds of rows, but it costs real time and memory for thousands that are only ever replaced wholesale.
Fix: use `shallowRef` and replace the whole array on reload. Only recommend this when the data is large.

**Large lists rendered all at once.**
`v-for` over hundreds or thousands of rows with complex row markup.
Fix: paginate (often the simplest and best UX), or use virtual scrolling for long scrollable lists. Don't suggest this for lists under a couple of hundred simple rows.

**`v-if` vs `v-show` on frequently toggled heavy content.**
`v-if` destroys and rebuilds the subtree on every toggle, while `v-show` only toggles CSS. Tabs and expanders flipped often with heavy content favor `v-show`. Rarely shown content, such as modals, favors `v-if`, so it isn't mounted until needed.

## 2. Data loading

**Duplicate or redundant fetches.**
The same endpoint fetched on mount by several components, or refetched on every filter change when the filtering could happen client-side (or the reverse: fetching everything and filtering huge sets client-side).
Fix: share the data through a composable, or move filtering to whichever side owns the data.

**Fetches without a guard against stale responses.**
Rapid filter changes can let an older, slower response overwrite a newer one, so the page shows results for the wrong filter. This is a correctness bug.
Fix: track a request id or use `AbortController`, and ignore responses that aren't the latest.

**Sequential awaits that could run in parallel.**
`await a(); await b(); await c();` where the calls are independent.
Fix: `await Promise.all([...])`.

## 3. Component weight and loading

**Heavy, rarely opened components imported eagerly.**
Modals, charts and editors used behind a click but imported at the top of a page.
Fix: `defineAsyncComponent(() => import('./HeavyModal.vue'))`. The win is real only if the component or its dependencies are large, so check before claiming it.

**Route views imported eagerly.** (The scanner flags this.)
For small apps the bundle difference may be negligible, so say so honestly. The win grows with the number and size of pages.

**Pages that remount and refetch on every visit.**
If users bounce between tabs and each visit refetches and rebuilds, `<KeepAlive>` around `<RouterView>` (optionally with `include`) keeps them alive. The tradeoffs are memory use and stale data, so mention both.

## 4. Correctness traps that look like style issues

**Destructuring props or reactive objects in `setup`.**
`const { items } = props` captures the value once and loses reactivity, so the component stops updating when the parent changes `items`.
Fix: use `props.items`, `toRefs(props)`, or `toRef(props, 'items')`.

**Mutating props.**
`props.item.status = 'done'` changes the parent's object behind its back. Vue warns for primitives but not for nested mutation.
Fix: emit an event, or copy the prop into local state when local editing is intended.

**Listeners, timers or observers without cleanup.**
`window.addEventListener`, `setInterval` or `ResizeObserver` in `onMounted` with no matching cleanup in `onUnmounted` leaks across route changes and keeps firing on dead components.

**Index keys on lists that change.** (The scanner flags this.)
These only cause bugs when items are inserted, removed or reordered, or when rows hold local state such as inputs or open/closed toggles. For static display tables, it's a convention issue, not a bug, so rank it accordingly.

## 5. Reuse patterns

Before proposing a new shared module, check what the project already has (`utils/`, `composables/`, a global stylesheet or design tokens) and extend that.

- **Same helper copied across files** (formatters, status-to-class maps, translations). Compare the bodies. Identical copies go to `utils/`. Near-identical copies may hide real inconsistencies, such as different date formats on different pages. That's worth pointing out as a user-visible issue, and unifying the copies changes behavior, so flag it.
- **The same loading, error and fetch shape in many views.** This is a candidate for a small composable, such as `useAsyncData(fetcher, deps)` returning `{ data, loading, error, reload }`. Only worth it at roughly 3 or more copies, and keep it small.
- **Copy-pasted modal scaffolding** (overlay, header, close button, footer buttons, transition CSS). Suggest a `BaseModal.vue` with slots (`header`, `default`, `footer`) that owns the overlay, Escape and click-outside handling, focus, and the transition. The CSS savings alone are often hundreds of lines.
- **The same table, card or badge markup in several views.** Candidates for small presentational components. Extract when the markup and behavior genuinely match, not just because they look similar.
- **Rule of thumb:** two copies are a note, three or more are a recommendation. Don't extract an abstraction whose callers would need many options to cover their differences.

## 6. Structure

- **Very large components** (roughly 500 lines of template plus script, not counting styles). Look for self-contained regions with their own data and handlers, such as a KPI strip, a chart panel or a table with its filters. Those are natural child components. Logic groups such as "everything about purchase orders" make natural composables.
- **Mixed API styles** (Options API, `setup()` functions and `<script setup>` in one codebase). Recommend converging on the project's dominant style only when touching those files anyway. It's rarely worth a dedicated refactor.
- **Debug logging left in** (`console.log` in render paths or formatters). Cheap to remove, and noisy in production consoles.
