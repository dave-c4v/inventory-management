# Implementation: Inventory CSV Export

**Mode**: default | **Date**: 2026-12-01 | **Status**: Complete

## 1. Changes (4 files)

**Created**: `client/src/utils/csv.js` - `toCsv(rows, columns)` (RFC 4180 quoting, formula-injection guard, raw numbers) and `downloadCsv(filename, csv)` (Blob download with UTF-8 BOM for Excel)
**Modified**: `client/src/views/Inventory.vue` - Export CSV button beside search; exports `filteredItems` (filters + search + display order) as `inventory-YYYY-MM-DD.csv`; disabled when no rows
**Modified**: `client/src/locales/en.js`, `ja.js` - `inventory.exportCsv`, `inventory.exportCsvTitle`

## 2. Quality (Tests: manual/E2E | Security: formula injection handled | Docs: inline comments)

**Tests**: No frontend test framework in the repo. `toCsv` was checked in Node: quotes, commas, newlines, negative numbers, formula prefixes, Unicode and null/NaN. E2E with Playwright: 32 rows exported, matching "32 SKUs", BOM present, button disabled on an empty search, no console errors. `npm run build` passes.
**Not verified**: Japanese locale export, export with warehouse/category filters applied, hover/focus visuals.

## 3. Decisions

**Client-side export**: Built from data already loaded | Why: no backend change, and the file always matches what's on screen | Alt: `/api/inventory/export` endpoint
**Raw numeric cells**: No currency symbol or thousands separators | Why: spreadsheets parse them as numbers | Trade-off: Unit Cost shows `89.5`, not `89.50`
**Translated text columns**: Headers, names, categories and status follow the current locale, matching the table

## 4. Handoff

**Run**: `/epcc-commit` when ready
**Blockers**: None
**TODOs**: The table shows `¥` with unconverted USD values in JPY mode (existing behaviour). The CSV exports the raw USD numbers, and no column says which currency they are in.
