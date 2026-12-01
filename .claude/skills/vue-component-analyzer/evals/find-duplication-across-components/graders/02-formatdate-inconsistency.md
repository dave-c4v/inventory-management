---
type: llm
focus: trace
weight: 1
---

The report notes that the `formatDate` copies aren't identical (some hardcode 'en-US' while others use the current locale), so merging them changes or fixes user-visible behavior.
