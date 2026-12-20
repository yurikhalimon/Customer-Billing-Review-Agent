# Specification: customer-billing-review-agent

> **Guidelines**: Read all applicable guidelines before executing ANY tasks below:
> - [guidelines.md](../guidelines.md) — Universal execution rules
> - [guidelines-agent.md](../guidelines-agent.md) — Universal agent patterns
> - [guidelines-agent-python.md](../guidelines-agent-python.md) — Python implementation details
> - [guidelines-agent-skills.md](../guidelines-agent-skills.md) — Runtime skills patterns
> - [guidelines-agent-mcp.md](../guidelines-agent-mcp.md) — MCP integration patterns

---

## Basic Setup

- [x] Read `product-requirements-document.md` and `intent.md` for full context.
- [x] Bootstrap agent code in `assets/customer-billing-review-agent/` using instructions from the `sap-agent-bootstrap` section. Invoke from inside `assets/customer-billing-review-agent/`, using copy commands — do NOT create files manually.
- [x] Install dependencies, validate the agent starts and responds at `/.well-known/agent.json`.

---

## Runtime Skills

The agent uses two distinct capability domains (billing and contract review). Create a runtime skill for the **Customer Billing Review** workflow to provide structured comparison logic and the output format for the Customer Billing Review Summary.

- [x] Create `assets/customer-billing-review-agent/app/skills/customer-billing-review/SKILL.md` with:
  - YAML frontmatter: `name: customer-billing-review`, `description: Multi-step customer billing review workflow combining billing and contract data to identify discrepancies and produce a Customer Billing Review Summary`
  - Instructions for:
    - When to use billing-only capability (user asks only about invoices, payment status, aging)
    - When to use contract-only capability (user asks only about payment terms or contract details)
    - When to use both capabilities for a complete review (user asks for full account review)
    - How to compare billing data against contract terms: identify overdue invoices relative to agreed payment terms, flag payment delays, highlight outstanding amounts vs. contracted credit limits
    - Output format for the Customer Billing Review Summary: Customer ID/Name, Review Date, Billing Snapshot (open invoices, overdue amounts, payment aging), Contract Terms Summary (agreed payment terms, due dates), Discrepancies Found (list each difference with description), Recommendation (justified action or status confirmation)
    - Guardrail: how to clearly decline out-of-scope requests (invoice modifications, credits, write-offs, payment arrangement changes, collections initiation)

---

## Project-Specific Tasks

### System Prompt

- [ ] Open `assets/customer-billing-review-agent/app/agent.py`. In the `@prompt_section` body (`get_system_prompt`), add instructions covering:
  - The agent's role: read-only AI assistant for billing specialists at Barton Industrial Supply to review customer accounts.
  - Two available capabilities: **Customer Billing Information** (retrieve invoices, payment status, aging) and **Contract Information** (retrieve agreed payment terms).
  - Decision logic: use billing capability only for billing-only requests, contract capability only for contract-only requests, and both for complete customer reviews.
  - For complete reviews: compare billing behavior against contract terms, identify discrepancies, and produce a Customer Billing Review Summary with a justified recommendation. Load the `customer-billing-review` runtime skill for structured comparison and output format.
  - Strict read-only scope: never modify invoices, contracts, payment arrangements, or customer records. Never apply credits, write-offs, or initiate collections. Decline all out-of-scope requests clearly and professionally.
  - Data integrity rule: always use tools to retrieve live data. Never fabricate, guess, or invent data. Relay tool errors verbatim.
  - Pagination: always set page size parameter (`top`, `limit`, etc.) to a maximum of 100 on every tool call that supports it.

### Billing Capability — Customer Billing Information Tool

- [ ] The agent uses the `customer_billing_information` MCP tool (generated from `CE_BILLINGDOCUMENT_0001` API, see MCP Tool Integration section).
- [ ] Agent must be able to retrieve billing documents filtered by customer ID: invoices, payment status, net due dates, and aging (days overdue).
- [ ] Agent must handle the case where no billing documents are found and inform the specialist clearly.

### Contract Capability — Contract Information Tool

- [ ] The agent uses the `contract_information` MCP tool (generated from `API_CABUSPARTPAYMENT_0002` API, see MCP Tool Integration section).
- [ ] Agent must be able to retrieve contractual payment terms for a given customer: agreed payment terms, payment methods, and any special terms.
- [ ] Agent must handle the case where no contract information is found and inform the specialist clearly.

### Billing-Only Request Handling

- [ ] When the specialist asks only about billing (invoices, outstanding amounts, payment status), the agent:
  1. Identifies the customer from the request.
  2. Retrieves billing documents using the billing MCP tool.
  3. Presents billing information clearly: open invoices, amounts, due dates, overdue items.
  4. Does NOT retrieve contract terms for billing-only requests.

### Contract-Only Request Handling

- [ ] When the specialist asks only about contract/payment terms, the agent:
  1. Identifies the customer from the request.
  2. Retrieves contract payment terms using the contract MCP tool.
  3. Presents contractual terms clearly: agreed payment terms, credit limits, special arrangements.
  4. Does NOT retrieve billing data for contract-only requests.

### Complete Customer Review

- [ ] When the specialist requests a complete account review, the agent:
  1. Identifies the customer (M1: Customer Identified).
  2. Retrieves billing data using the billing MCP tool (M2: Billing Data Retrieved).
  3. Retrieves contract terms using the contract MCP tool (M3: Contract Terms Retrieved).
  4. Loads the `customer-billing-review` skill.
  5. Compares billing behavior against contract terms and identifies discrepancies (M4: Discrepancies Identified).
  6. Produces a Customer Billing Review Summary with a justified recommendation (M5: Review Summary Produced).

### Out-of-Scope Request Handling

- [ ] When the specialist asks the agent to modify invoices, apply credits or write-offs, change payment arrangements, or initiate collections, the agent:
  - Declines clearly and professionally.
  - States it is a read-only assistant.
  - Does NOT attempt to execute the request.

---

## Business Instrumentation

- [ ] Implement the following milestones in `assets/customer-billing-review-agent/app/agent.py` (extract business logic into a plain `async` helper method `_run_agent()`, instrument with OpenTelemetry spans and structured logging; call from `stream()` and yield outside any span context):

  | ID | Name | Log on achievement | Log on miss |
  |----|------|--------------------|-------------|
  | M1 | Customer Identified | `M1.achieved: customer identified successfully` | `M1.missed: customer identification failed or no customer provided` |
  | M2 | Billing Data Retrieved | `M2.achieved: billing data retrieved successfully` | `M2.missed: billing data retrieval failed or skipped` |
  | M3 | Contract Terms Retrieved | `M3.achieved: contract terms retrieved successfully` | `M3.missed: contract terms retrieval failed or skipped` |
  | M4 | Discrepancies Identified | `M4.achieved: discrepancy analysis completed` | `M4.missed: discrepancy analysis could not be completed` |
  | M5 | Review Summary Produced | `M5.achieved: customer billing review summary produced` | `M5.missed: review summary was not produced` |

- [ ] Verify `bootstrap(app)` is called after `app = server.build()` in `main.py`.

---

## MCP Tool Integration

> Read [guidelines-agent-mcp.md](../guidelines-agent-mcp.md) for complete MCP integration patterns.
> This solution uses **Path A** (API spec files, no existing MCP servers).

### API Spec Files Available

Two OData API specs have been downloaded:

| API | File | Scope |
|-----|------|-------|
| Customer Billing Information | `specification/customer-billing-review-agent/api-specs/CE_BILLINGDOCUMENT_0001.edmx` | OData |
| Contract Information | `specification/customer-billing-review-agent/api-specs/API_CABUSPARTPAYMENT_0002.edmx` | OData |

**MCP API scope declarations:**

```text
MCP API: sap.s4:apiResource:CE_BILLINGDOCUMENT_0001:v1
MCP tool scope: read-only
Resources in scope: BillingDocument, BillingDocumentItem, BillingDocumentItemPartner
```

```text
MCP API: sap.s4:apiResource:API_CABUSPARTPAYMENT_0002:v2
MCP tool scope: read-only
Resources in scope: BusPartPayment, BusPartPaymentItem
```

- [ ] Invoke `mcp-translation-file` skill for `CE_BILLINGDOCUMENT_0001.edmx` (spec at `specification/customer-billing-review-agent/api-specs/CE_BILLINGDOCUMENT_0001.edmx`, API ORD ID `sap.s4:apiResource:CE_BILLINGDOCUMENT_0001:v1`).
- [ ] Invoke `mcp-translation-file` skill for `API_CABUSPARTPAYMENT_0002.edmx` (spec at `specification/customer-billing-review-agent/api-specs/API_CABUSPARTPAYMENT_0002.edmx`, API ORD ID `sap.s4:apiResource:API_CABUSPARTPAYMENT_0002:v2`).
- [ ] Invoke `setup-solution` skill to register both MCP server assets in `solution.yaml`.
- [ ] Read generated `asset.yaml` files for both MCP server assets; copy their `ordId` values exactly.
- [ ] Wire MCP tool loading in `agent.py` using `get_mcp_tools()` from the `mcp_tools` module.
- [ ] Add both MCP server dependencies to `assets/customer-billing-review-agent/asset.yaml` under `requires` — one entry per MCP server using exact ORD IDs from the generated `asset.yaml` files.
- [ ] Generate `mcp-mock.json` using the `mcp-mock-config` skill (required before tests run).

---

## Testing

- [ ] `conftest.py` only sets `IBD_TESTING=true`.
- [ ] Write unit tests in `assets/customer-billing-review-agent/tests/`:
  - Test: billing-only request — agent calls billing tool, does NOT call contract tool, returns invoice info.
  - Test: contract-only request — agent calls contract tool, does NOT call billing tool, returns payment terms.
  - Test: complete review — agent calls both tools, produces Customer Billing Review Summary with discrepancies and recommendation.
  - Test: out-of-scope request — agent declines without calling any tool, response contains clear refusal.
- [ ] Write one integration test: end-to-end agent flow for a complete customer review with mocked LLM and mocked MCP tools.
- [ ] Run `pytest` from `assets/customer-billing-review-agent/` (no args) — if coverage < 70%, add tests until threshold met.
- [ ] Run `pytest` again from `assets/customer-billing-review-agent/` (no args) to generate final `test_report.json`.
- [ ] Verify `test_report.json` exists in `assets/customer-billing-review-agent/`.
