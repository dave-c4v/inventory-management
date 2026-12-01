---
name: saas-sidebar-redesign
description: Redesign a Vue 3 application's UI into a modern SaaS-style interface - a vertical navigation sidebar on the left instead of a top nav bar, design tokens, consistent spacing, and a polished professional look. Use when asked to "redesign the UI", "add a sidebar", "switch to sidebar navigation", "make it look like a SaaS app", "modernize the layout", or "make the UI more professional" in a Vue 3 project.
---

# SaaS Sidebar Redesign (Vue 3)

Turns an existing Vue 3 app's shell into a left-sidebar SaaS layout and brings every page onto one set of design tokens. This is a visual redesign only. Behavior, data flow and routes stay exactly as they are.

Reference files in this skill:

- `references/tokens.css` - design-token template (colors, spacing, radii, shadows, type, layout)
- `references/AppSidebar.vue` - reference sidebar component (collapse, mobile drawer, a11y)
- `references/qa-checklist.md` - polish and verification checklist

## Guardrails

Always:

- Change presentation only: templates for layout, and styles. Do not change script logic, data fetching, API calls, props/emits contracts, store/composable behavior or route paths.
- Read every CLAUDE.md in the project first and follow it. That includes subagent delegation rules (for example "all .vue edits go through vue-expert"), "no emojis" rules and comment conventions.
- Keep i18n working. If the app uses translation keys, add any new labels (nav items, "Collapse sidebar", "Open menu") to **every** locale file, and replace hardcoded nav labels with keys.
- Use inline SVG icons (stroke, 20x20, `currentColor`). Don't add an icon library or UI framework unless the app already depends on one.
- Work in small, reviewable steps: tokens, then shell, then global styles, then one group of views/components at a time. Make sure the app builds after each step.
- Comment non-obvious layout logic, such as why a breakpoint switches to a drawer or why a dropdown opens upward.

Never:

- Never rename or remove existing CSS classes that scripts or tests select on. Restyle them instead.
- Never use `index` as a `v-for` key in new markup.
- Never store anything other than UI preferences (such as sidebar collapsed) in localStorage, and wrap every access in try/catch.

## Workflow

### 1. Discover

Find and note the following before editing anything:

- **Entry file**: `src/main.js` or `src/main.ts`, where the router and global CSS are registered.
- **Routes**: the router definition (inline in main, or `src/router/index.*`). List each path, its component, and any `meta` (title, icon).
- **Shell**: the root component (usually `src/App.vue`). Identify the current nav markup, brand/logo, header actions (profile menu, language switcher, notifications, search) and any global bar rendered on every page (filters, breadcrumbs).
- **Global styles**: where shared classes live (`App.vue` unscoped `<style>`, `src/assets/*.css`, `src/styles/*`). List the shared classes such as `.card`, `.badge`, tables and page headers.
- **Palette and spacing in use**: grep for hex colors and spacing values across `.vue` files to find the dominant colors and the most common gaps and paddings:
  ```bash
  grep -rhoE '#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b' src --include='*.vue' --include='*.css' | sort | uniq -c | sort -rn | head -30
  grep -rhoE '(padding|margin|gap):[^;]+' src --include='*.vue' | sort | uniq -c | sort -rn | head -30
  ```
- **Existing UI framework** (Vuetify, Element Plus, PrimeVue, Tailwind). If there is one, build the sidebar with its primitives and map tokens onto its theme instead of writing parallel CSS.
- **i18n**: how labels are translated (`vue-i18n`, a custom `t()`, or none) and where the locale files are.

### 2. Baseline

Capture each route's current look before changing anything. Use Playwright screenshots at 1440px and 375px if Playwright tools are available; otherwise list the routes and states to check by hand. Note anything already broken, so it isn't blamed on the redesign.

### 3. Tokens

Create `src/styles/tokens.css` from `references/tokens.css`:

- **Seed it from the app's palette** found in step 1. Map the dominant text, muted, border, surface and accent colors onto the token names. Keep the brand's accent color; the goal is consistency, not a new brand.
- Keep the 4px spacing scale (`--space-1` .. `--space-12`) and the semantic layout tokens (`--page-padding`, `--card-padding`, `--section-gap`).
- Import it **once**, first, in the entry file: `import './styles/tokens.css'`.

### 4. Shell

Build `src/components/AppSidebar.vue` from `references/AppSidebar.vue`, matching the project's component style (`<script setup>` vs `setup()` return, JS vs TS):

- **Brand** at the top. It shows the full name when expanded and a monogram or logo mark when collapsed.
- **Nav items from one array** (`{ to, labelKey | label, icon }`), derived from the route list found in step 1. Use `router-link`; style `.router-link-active` / `.router-link-exact-active` (use exact-active for `/` so Home isn't always lit). `router-link` already sets `aria-current="page"`.
- **Header actions move to the sidebar footer** (profile menu, language switcher) or to a slim top bar in the content column if there are more than two. Dropdowns anchored in the footer must open **upward** and stay inside the viewport.
- **Three responsive tiers.** CSS media queries set the base layout so there's no flash on first paint. JS (`matchMedia`) only tracks which tier is active, so the toggle knows what to do.
  - **Desktop (>= 1024px):** the sidebar sits in the layout. A collapse toggle switches between `--sidebar-width` and the icons-only `--sidebar-width-collapsed`. Save the state in localStorage with try/catch.
  - **Tablet (768-1023px):** the sidebar is always an icons-only rail in the layout, and the saved desktop preference is ignored. The toggle expands it temporarily as an **overlay** with a scrim, so the content doesn't reflow. It closes on scrim click, Escape, route change, or leaving the tier.
  - **Phone (< 768px):** an off-canvas drawer opened from a hamburger button in a slim top bar, with a dimmed overlay. It closes on overlay click, Escape and route change. (A 72px rail would take about 20% of a 375px screen.)
- **One state class for icons-only:** the root gets `.is-rail` whenever it shows icons only (desktop collapsed, or tablet not expanded). Footer components style their compact state from `:global(.app-sidebar.is-rail)` with no media query, so they follow what is actually on screen. In rail mode, every icon keeps a `title`/`aria-label`, and footer dropdowns open upward and to the right of the rail.

Rewrite the root shell as a grid:

```
.app-shell  { display: grid; grid-template-columns: var(--sidebar-current) 1fr; min-height: 100vh; }
.app-main   { min-width: 0; }            /* lets wide tables scroll instead of stretching the grid */
.app-content{ padding: var(--page-padding); max-width: var(--content-max-width); margin: 0 auto; }
```

Global bars that used to sit under the top nav (filters, breadcrumbs) go at the top of `.app-main`, sticky if they were sticky before. Remove any `max-width` container they had of their own so they line up with page content.

### 5. Spacing and polish pass

1. **Global styles**: point every shared class at tokens: `.card` padding is `--card-padding`, page header margin is `--section-gap`, grid gaps are `--space-5`/`--space-6`, radii are `--radius-*`, borders are `--color-border`.
2. **Page structure**: each view should start with the same page header (title + subtitle), then a consistent `--section-gap` between sections. Fix one-off margins that break this rhythm.
3. **Component sweep**, one file group at a time (views, then modals, then small components): replace hex colors with the nearest token and odd spacing values (`0.813rem`, `1.125rem` paddings) with the nearest `--space-*`. Status colors map onto `--color-success|warning|danger|info` and their `-soft` backgrounds.
4. **Interaction polish**:
   - Every interactive element gets a hover state and a visible `:focus-visible` ring (`--focus-ring`).
   - Transitions use `--transition-fast`.
   - Buttons share one height scale.
   - Tables get sticky header backgrounds and row hover.
5. **Respect `prefers-reduced-motion`**: disable the sidebar width transition and drawer slide.

### 6. Verify

Work through `references/qa-checklist.md`. At minimum:

- The production build (`npm run build`) passes with no new warnings.
- Every route renders; the console has no errors or Vue warnings.
- Data still loads and filters still work, because behavior must not have changed.
- The sidebar's active state is correct on every route, including the root route.
- Collapse works and persists across a reload.
- The mobile drawer works at 375px and there's no horizontal page scroll.
- Keyboard: Tab reaches every nav item and the toggle, focus rings are visible, Escape closes the drawer.

Report what changed, file by file, and anything from the baseline that was already broken.
