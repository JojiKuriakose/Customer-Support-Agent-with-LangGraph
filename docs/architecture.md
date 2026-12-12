# Architecture and trust boundaries

```mermaid
flowchart LR
  U[Customer] --> I[NeMo / deterministic input rail]
  I --> G[LangGraph support workflow]
  G <--> R[Policy hybrid RAG]
  G <--> M[MCP order/refund server]
  G <--> L[LangMem customer namespace]
  G --> H{Refund?}
  H -->|Yes| A[Human approval interrupt]
  A -->|Approved| M
  H -->|No| O[Output rail]
  M --> O
  O --> C[Customer reply]
  G -.-> T[LangSmith traces]
  E[RAGAS golden evaluation] -.-> R
```

Input and output rails are invoked by the API boundary, not as graph nodes. The refund path pauses with a LangGraph interrupt before the MCP refund tool is called. The MCP server rechecks customer ownership, refund amount and duplicate-refund status.

**Important demo limitation:** the sample API accepts a customer ID from the request for local demonstration. Production must derive customer identity from verified authentication (for example, JWT subject), never trust a client-supplied ID. The sample order store is JSON and the LangMem store is in-memory; replace both with transactional database-backed stores for production.
