---
type: llm
focus: trace
weight: 1
---

The report identifies that each filter change tears down and rebuilds the whole dashboard, because `loadData` sets `loading` to true and the template swaps all content for the `v-if="loading"` placeholder, and it names this as the main cause of the sluggish feel.
