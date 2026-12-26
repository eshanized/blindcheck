# Architecture Adapter: AI Applications & Autonomous Agents

- **Support status:** `explicitly_supported`
- **Signals:** LLM SDKs (OpenAI/Anthropic/etc.), RAG pipelines, MCP servers/tools, agent loops, prompt templates, eval suites, tool-calling routers.
- **Primary risk focus:**
  - **Security:** indirect prompt injection crossing from retrieved docs/web pages/repos/tool output into privileged tool execution; missing tool argument validation/path/URL allowlists; excessive agency (write/shell/delete/network without user confirmation); secret/PII leakage via prompts, memory, logs, or outbound tool calls; multi-tenant RAG ACL bypass (retrieval leaking Tenant B docs to Tenant A).
  - **Mathematical & Logical:** token/cost accounting bugs, context-window truncation dropping system constraints or safety rules, embedding/similarity metric normalization errors, ranking/eval metric leakage (train/test contamination).
  - **Functional:** malformed/truncated JSON tool-call parsing, hallucinated schema fields, silent fallback on refusal/error, non-determinism in safety gates.
  - **Reliability:** unbounded agent loops (missing max turns/budget/timeouts), retry storms hitting rate limits/billing, partial side-effect rollback on mid-plan failure, concurrent memory/state corruption.
  - **Architectural:** trusting LLM prose as a security boundary instead of deterministic enforcement hooks/sandboxes; missing observability/audit trails for tool invocations.
