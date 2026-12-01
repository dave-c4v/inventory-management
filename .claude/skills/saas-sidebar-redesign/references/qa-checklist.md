# QA checklist - SaaS sidebar redesign

Work through each item and note any failure along with its route and viewport.

## Build and runtime

- [ ] `npm run build` succeeds with no new warnings
- [ ] Every route renders without console errors or Vue warnings
- [ ] Data loads on every page; loading and error states still display
- [ ] Global filters/toolbars still change the data exactly as before
- [ ] Modals and dropdowns still open, close and submit

## Sidebar

- [ ] Active item matches the current route on every route (the root `/` only lights up on itself)
- [ ] Nav labels are translated in every locale, with no hardcoded strings left
- [ ] In icons-only (rail) mode, items show the icon only, with a tooltip/aria-label
- [ ] Footer dropdowns (profile, language) open upward and stay inside the viewport, in both expanded and collapsed states
- [ ] Brand block is legible when expanded and when collapsed

## Responsive (check 1440px, 1024px, 900px, 768px, 375px)

- [ ] 1024px and up: the sidebar is in the layout; the collapse toggle switches to icons-only and the choice persists after a reload
- [ ] 768-1023px: the sidebar is an icons-only rail regardless of the saved desktop preference, and there's no top bar
- [ ] 768-1023px: the toggle expands the rail as an overlay (content does not shift); it closes on scrim click, Escape, navigation and resizing out of the range
- [ ] 768-1023px: the saved desktop preference is unchanged after using the tablet toggle
- [ ] Below 768px: the sidebar becomes a drawer and a top bar with a menu button appears
- [ ] Drawer closes on overlay click, Escape and route change
- [ ] Footer dropdowns open upward and stay on screen in rail mode (desktop collapsed and tablet)
- [ ] Filter bar stays sticky with no gap at the top on tablet, and sits under the top bar on phone
- [ ] No horizontal page scroll at 375px; wide tables scroll inside their container
- [ ] Stat/KPI grids reflow without overlapping text

## Visual consistency

- [ ] Every page starts with the same page-header pattern (title, subtitle, spacing)
- [ ] Card padding, radii and borders are identical across pages
- [ ] Section spacing follows `--section-gap`; no one-off large/small gaps
- [ ] No hex colors left in shared/global styles; component styles use tokens for text, borders, surfaces and status colors
- [ ] Status badges use the same color mapping everywhere
- [ ] Buttons and selects share one height (`--control-height`)

## Accessibility

- [ ] Tab order: skip-to-content (if present), sidebar nav, toggle, then page content
- [ ] Visible `:focus-visible` ring on every interactive element
- [ ] `<nav aria-label="...">` wraps the sidebar links; active link has `aria-current="page"`
- [ ] Icon-only buttons have `aria-label`s
- [ ] Text contrast is at least 4.5:1 for body text on the sidebar and on cards
- [ ] `prefers-reduced-motion` disables the sidebar/drawer animation
