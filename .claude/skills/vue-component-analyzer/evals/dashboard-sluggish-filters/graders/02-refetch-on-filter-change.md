---
type: llm
focus: trace
weight: 1
---

The report notes that every filter change refetches all four endpoints, including the backlog request (`api.getBacklog()`), which doesn't take any filters and doesn't need to be refetched.
