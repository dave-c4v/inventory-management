---
name: vue-component-analyzer
description: Analyze Vue 3 single-file components for performance problems and code-reuse opportunities, then report ranked, verified suggestions and offer to apply the ones the user picks. Use this whenever someone asks to analyze, audit, review or "look over" Vue components or views; asks why a Vue page is slow, laggy or re-rendering too much; mentions a component that's too big or hard to work with; wants duplicated code found or pulled into composables, shared components or utils; or asks what to refactor or optimize on the frontend of a Vue project, even if they don't say "analyze". Not for whole-stack dead-code cleanup (that's /optimize) or for building new features.
---

# Vue Component Analyzer

Finds what is actually worth changing in a set of Vue 3 components and explains why. It covers three things: runtime performance, duplicated code that should be shared, and component structure. The output is a short ranked report in the chat. Nothing in the code changes until the user picks which suggestions to apply.

The value is in judgment, not in the length of the list. A bundled script collects the mechanical facts fast. Your job is to verify them against the real code, weigh them in context, and say plainly which ones matter. A clean component should get a short report.

## 1. Decide the scope

Use the first of these that applies, and state it on the report's first line:

1. **Files or folders the user named.** Analyze exactly those.
2. **Changed components.** Run `git status --porcelain` (and `git diff --name-only <main-branch>...HEAD` on a feature branch) and keep the `.vue` files. This keeps routine runs fast and focused on what someone is working on.
3. **Nothing changed.** Analyze the whole source root.

The source root is the directory holding the app's `.vue` files: `client/src` in this repo, or `src/` in most Vue projects. Cross-file reuse is always checked against the whole source root, even when only one file is in scope, because "this helper already exists in 6 other files" is exactly the kind of finding a narrow scan would miss.

## 2. Run the scanner

```bash
python3 <this-skill-dir>/scripts/vue_scan.py <targets...> --reuse-root <source-root>
```

It prints markdown with an overview table (sizes and API style per component), per-component signals, cross-file duplicates (same-named helpers, CSS classes copied across files, hand-rolled loading/error state), and routing issues (eagerly imported route views, views nothing imports). It uses only the standard library.

Everything it prints is a **lead, not a finding**. It's regex-based, so it can't tell a 5-row list from a 5,000-row one, or a cheap formatter from an expensive filter.

## 3. Verify and look deeper

Open the flagged code and confirm each signal before it goes in the report. For each one, ask:

- **Is it real?** Two helpers with the same name may do different things, so compare the bodies. A "missing import" may be globally registered in `main.js`.
- **How much does it matter here?** Weigh how big the data is, how often it re-renders (does it depend on filters that change constantly?), and whether the work happens once per render or once per `v-for` row.
- **Is it a correctness bug in disguise?** An unimported component renders nothing. An index key on an editable or reorderable list can mix up rows. These outrank any performance tweak.

While you're in the largest components, also look for the patterns a regex can't see, listed in `references/checklist.md`. Read that file when the scope includes any component over ~300 lines, or when the user asks about performance specifically. It covers expensive work in computed properties, watchers that should be computed, props destructured out of reactivity, heavy modals that could load lazily, and similar.

Drop false positives quietly. Mention in one line how many signals you discarded so the user knows they were checked.

## 4. Write the report

Rank by **impact × confidence**, with effort as the tiebreaker. Use this structure, and leave out any section that would be empty:

```markdown
## Vue component analysis: <scope, e.g. "3 changed components" or "client/src (19 components)">

<2-3 sentences: overall health and the top 2-3 wins in plain terms.>

### Fix first

Bugs found along the way (broken rendering, wrong keys on lists that change, leaks).

### Performance

### Code reuse

### Structure

### Checked and fine

<optional: notable signals you looked at and decided not to act on, one line each with the reason>
```

Write each finding as a numbered item (numbering runs across sections, so the user can say "do 2 and 5"):

```markdown
**3. `formatDate` is copy-pasted in 7 components** · effort S
`client/src/views/Orders.vue:142`, `client/src/views/Dashboard.vue:610` (+5 more)
Why: four copies format as "Jan 5, 2025" and three as "1/5/2025", so dates already look different from page to page, and every fix has to be made 7 times.
Fix: move one version to `src/utils/date.js` and import it everywhere. About 60 lines removed.
```

Some guidance for writing these well:

- **Be concrete about the why.** "Re-runs `filter()` over 250 orders on every keystroke in the search box" is useful. "May impact performance" isn't.
- **Quantify where you can:** copies, lines removed, rows per render.
- **Keep fix sketches short:** a sentence, or a few lines of code when the shape of the change isn't obvious.
- **Effort:** S (minutes, mechanical), M (an hour, touches a few files), L (a real refactor that needs testing).
- **Don't recommend micro-optimizations** like `v-once`, `v-memo` or `shallowRef` unless the data size justifies it. For a 20-row table, say it's fine. Padding the list with low-value items buries the ones that matter.
- **Respect the project's conventions.** Check CLAUDE.md and the existing code for patterns already in use (an existing `utils/` folder, existing composables, the design-token stylesheet) and point fixes at those rather than inventing new structure.

End the report by asking which items to apply. Suggest a sensible first batch, for example "1, 3 and 4 are quick and low-risk".

## 5. Apply what the user picks

Only after the user chooses:

- **Follow the project's delegation rules.** If CLAUDE.md routes `.vue` work to a specialist agent (this repo requires the `vue-expert` agent for any significant `.vue` change), hand the work to that agent with a precise brief: the finding numbers, the exact files and lines, the intended end state, and that behavior must not change.
- **Keep refactors behavior-preserving.** Reuse and structure changes shouldn't alter what users see. If a fix does change behavior (unifying two date formats, for instance), point that out before applying it.
- **Verify afterwards.** Re-run the scanner on the touched files, run the build (`npm run build` in the client directory) and any existing tests, and check the affected pages in the browser if the project has a browser tool set up. Report what was verified and what wasn't.
