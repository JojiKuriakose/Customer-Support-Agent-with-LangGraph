# Shop Support Agent 🛍️

A portfolio project demonstrating a guardrailed e-commerce support agent: policy-grounded RAG, MCP order tools, customer-scoped LangMem, LangGraph human approval before refunds, RAGAS evaluation and LangSmith tracing.

## Features

- **Policy RAG:** hybrid BM25 + Chroma retrieval over Markdown policy files. Answers are restricted to retrieved policy context; offline mode returns source excerpts rather than inventing a synthesis.
- **MCP boundary:** order lookup and refund execution live on a separate MCP server. The MCP server enforces customer ownership and validates refund amount and duplicate refunds.
- **Human-in-the-loop:** the refund node pauses using a LangGraph interrupt before the refund MCP tool is called.
- **Customer memory:** LangMem tools use a namespace containing the customer ID. The included InMemoryStore is for development only.
- **Safety rails:** input checks run before graph invocation and output checks run before the reply is returned. Optional NeMo Guardrails configuration is included.
- **Evaluation & observability:** ten goldens and a RAGAS evaluation script; LangSmith can be enabled with environment variables.

## Quick start (local)

Requires Python 3.11+.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate ; macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Start the MCP server in terminal 1:

```bash
python -m mcp_server.server
```

Start the API in terminal 2:

```bash
uvicorn app.api.main:app --reload --port 8000
```

Start the UI in terminal 3:

```bash
streamlit run app/ui.py
```

Open `http://localhost:8501`. The demo dataset contains `CUST-1001` and orders `ORD-1001` / `ORD-1003`. Use `CUST-1001` in the sidebar.

## Example API

```bash
curl -X POST http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"customer_id":"CUST-1001","message":"Where is order ORD-1001?"}'
```

For refund approval, submit a message such as `I want a refund for ORD-1001`. When LangGraph pauses, the customer view reports that the request was sent for review. Switch to **Reviewer console** to inspect the interrupt payload and approve or reject it; the UI calls `POST /approve` with the request's original `thread_id` and `decision` set to `approve` or `reject`. Pending requests are held in the current Streamlit session for this demo. The reviewer console is not authenticated and is not suitable for production; use an authenticated, role-restricted reviewer interface and shared persistent approval queue before deployment. Never expose approval controls to customers.

## Enable live LLM + LangSmith

Set `OPENAI_API_KEY` in `.env`. The model answers policy questions using retrieved context. With `OPENAI_API_KEY` set, the configured NeMo input/output flows are initialized; without it, deterministic safety rails remain active in offline demo mode. For LangSmith tracing set:

```dotenv
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your_key
LANGSMITH_PROJECT=shop-support-agent
```

LangChain/LangGraph integrations automatically emit traces when tracing is enabled.

## RAGAS evaluation

```bash
python scripts/evaluate_ragas.py
```

The script runs the ten golden questions through the retrieval/agent workflow and evaluates faithfulness, answer relevancy and context precision. Evaluation uses an LLM judge and requires provider credentials. Inspect `reports/ragas-result.json`. Treat scores as a baseline, not a guarantee; review failed examples manually.

## Docker Compose

```bash
docker compose up --build
```

- API: `http://localhost:8000`
- MCP server: `http://localhost:8001/mcp`
- Streamlit: `http://localhost:8501`

## Tests

```bash
pytest -q
```

## Project layout

```text
app/
  agent/graph.py          # LangGraph routing + refund interrupt
  api/main.py             # input/output rail boundary + REST endpoints
  guardrails/rails.py     # deterministic rails + optional NeMo adapter
  memory/store.py         # customer-scoped LangMem tools
  rag/retriever.py        # BM25 + Chroma hybrid retrieval
  services/mcp_client.py # MCP client boundary
mcp_server/server.py      # order lookup + refund tools
config/rails/             # NeMo Guardrails configuration
data/policies/            # source-of-truth policy corpus
data/golden/              # ten evaluation examples
scripts/                  # RAGAS evaluation
tests/                    # unit tests
```

## Security and production hardening checklist

- [ ] Authenticate users and derive customer ID from verified identity; remove client-controlled customer IDs.
- [ ] Put reviewer approval behind role-based access control, audit identity, and CSRF protection.
- [ ] Use PostgreSQL for orders, approvals, checkpoints and LangGraph store; use transactions/idempotency keys for refunds.
- [ ] Replace `InMemoryStore` with a persistent LangGraph store; keep customer namespaces tenant-scoped.
- [ ] Add MCP authentication, network policies, TLS, tool timeouts and schema validation.
- [ ] Configure real NeMo input/output flows and fail closed when required safety services are unavailable.
- [ ] Add rate limits, PII redaction, retention policies, secret management and structured audit logs.
- [ ] Add reranking, retrieval thresholds, policy versioning and citation validation.
- [ ] Add integration tests for restart/resume, cross-customer access, duplicate refund attempts and MCP outages.

## Design notes

This is a portfolio-grade starter, not a payment-ready production system. The sample order JSON and demo authentication are intentionally small. Refunds in the sample mutate a local JSON file; do not connect it to real payment rails.

## License

MIT.
