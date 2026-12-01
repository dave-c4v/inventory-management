// CSV export helpers (RFC 4180 style output, opened cleanly by Excel / Sheets)

// Cells starting with these characters can be interpreted as formulas by
// spreadsheet apps (CSV/formula injection), so they get a leading apostrophe.
const FORMULA_PREFIXES = ["=", "+", "-", "@", "\t", "\r"];

function escapeCell(value) {
  if (value === null || value === undefined) return "";
  // Numbers are emitted as-is so spreadsheets treat them as numeric
  // (negative numbers would otherwise trip the formula guard below).
  if (typeof value === "number")
    return Number.isFinite(value) ? String(value) : "";

  let text = String(value);
  if (FORMULA_PREFIXES.some((prefix) => text.startsWith(prefix))) {
    text = `'${text}`;
  }
  // Quote any cell containing a delimiter, quote or line break; double inner quotes
  if (/[",\r\n]/.test(text)) {
    text = `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

/**
 * Build a CSV string.
 * @param {Array<Object>} rows - data records
 * @param {Array<{header: string, value: (row: Object) => any}>} columns
 * @returns {string}
 */
export function toCsv(rows, columns) {
  const lines = [columns.map((col) => escapeCell(col.header)).join(",")];
  for (const row of rows) {
    lines.push(columns.map((col) => escapeCell(col.value(row))).join(","));
  }
  return lines.join("\r\n");
}

/**
 * Trigger a browser download of CSV content.
 * A UTF-8 BOM is prepended so Excel renders non-ASCII text (e.g. Japanese) correctly.
 */
export function downloadCsv(filename, csv) {
  const blob = new Blob(["﻿", csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
