---
type: llm
focus: trace
weight: 1
---

The report flags the many `console.log` calls in Reports.vue, including that some run in formatting/render paths that execute on every render or per row.
