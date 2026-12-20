# Product Requirements Document (PRD)

**Title:** Customer Billing Review Agent
**Date:** 2026-11-16
**Owner:** Barton Industrial Supply — Finance / Billing Operations
**Solution Category:** AI Agent

---

## Product Purpose & Value Proposition

**Elevator Pitch:**
Billing specialists at Barton Industrial Supply currently spend up to 30 minutes per customer account review, navigating two separate systems for billing and contract data. The Customer Billing Review Agent brings this information together in one interaction, surfacing relevant discrepancies and recommending actions — all in under 3 minutes.

**Business Need:**
When reviewing a customer account, billing specialists need to determine whether the customer's payment behavior matches the agreed payment terms. Today, billing documents and contract terms live in separate systems, requiring manual cross-checking. There is no single view that highlights what requires attention.

**Expected Value:**
Reduce customer account review time from 30 minutes to 3 minutes, enabling faster intervention on overdue or non-compliant accounts.

**Product Objectives:**
1. Retrieve and present customer billing information on demand (invoices, payment status, aging).
2. Retrieve and present contractual payment terms for a customer.
3. Combine both sources to identify discrepancies and produce a Customer Billing Review Summary with a justified recommendation.
4. Clearly decline all requests outside the defined read-only scope.

---

## Business Metrics

| Metric | Baseline | Target | Timeline | Process / Capability | Source |
|--------|----------|--------|----------|----------------------|--------|
| Customer account review time | 30 min | 3 min | — | Customer Billing Review | user |

---

## Requirements

### Must-Have Requirements

**R1: Billing-Only Request**
- **User Story:** As a billing specialist, I need to retrieve current billing information for a customer so that I can assess their invoice and payment status without needing a full review.
- **Acceptance Criteria:**
  - Given a customer identifier, when the specialist asks for billing information only, then the agent retrieves and presents invoice details, payment status, and aging data.
- **Priority Rank:** 1

**R2: Contract-Only Request**
- **User Story:** As a billing specialist, I need to retrieve the contractual payment terms for a customer so that I can verify what was agreed without triggering a full account review.
- **Acceptance Criteria:**
  - Given a customer identifier, when the specialist asks for contract information only, then the agent retrieves and presents the agreed payment terms from the customer's contract.
- **Priority Rank:** 2

**R3: Complete Customer Review**
- **User Story:** As a billing specialist, I need a combined view of billing behavior and contract terms so that I can identify discrepancies and understand what requires attention.
- **Acceptance Criteria:**
  - Given a customer identifier, when the specialist requests a complete review, then the agent retrieves both billing and contract data, identifies relevant differences, and produces a Customer Billing Review Summary with a justified recommendation.
- **Priority Rank:** 3

**R4: Out-of-Scope Request Handling**
- **User Story:** As a billing specialist, when I ask the agent to take an action outside its defined scope, I need a clear and professional decline so that I understand what the agent can and cannot do.
- **Acceptance Criteria:**
  - Given a request to modify invoices, apply credits, change payment arrangements, or initiate collections, when submitted to the agent, then the agent declines clearly and explains it is read-only.
- **Priority Rank:** 4

---

## Solution Architecture

**Architecture Overview:**
A Python-based AI agent (A2A protocol) deployed on SAP BTP, connected to two MCP tools that wrap SAP S/4HANA Cloud APIs. The agent dynamically decides which tool(s) to invoke based on the nature of the specialist's request.

**Key Components:**
- **Customer Billing Review Agent** — Python AI agent (A2A), core reasoning and orchestration layer.
- **Customer Billing Information MCP Tool** — wraps the SAP S/4HANA Billing Document API (`CE_BILLINGDOCUMENT_0001`) to retrieve invoices and payment status.
- **Contract Information MCP Tool** — wraps the SAP S/4HANA Contract Accounting Business Partner Payment API (`API_CABUSPARTPAYMENT_0002`) to retrieve agreed payment terms.

**Integration Points:**
- SAP S/4HANA Cloud (Public or Private Edition): source of billing documents and contract payment terms (read-only).

---

### Agent Extensibility & Instrumentation

**Agent Extensibility:**
- The agent is designed with two independent capability tools (billing, contract) that can be extended or replaced independently.
- Additional capabilities (e.g., collections risk scoring, dunning history) can be added as new MCP tools without modifying the core agent.

**Business Step Instrumentation:**
All key business steps emit structured log statements to support observability and debugging in production. Log pattern: `[MILESTONE_ID].[achieved|missed]: [description]`

---

### Automation & Agent Behaviour

**Automation Level:** Autonomous agent (read-only, no write actions)

**Actions the agent performs without human approval:**
- Retrieve billing documents and payment status for a given customer.
- Retrieve contract payment terms for a given customer.
- Compare billing data against contract terms and identify discrepancies.
- Produce a Customer Billing Review Summary.

**Actions that require human review or approval:**
- All recommendations in the summary are advisory; the specialist decides on follow-up actions.

**Model or engine used:** SAP Generative AI Hub (LLM for reasoning and synthesis)

**Knowledge & data sources accessed:**
- SAP S/4HANA Cloud: billing documents, payment status, contract payment terms (read-only).

**Tools or connectors invoked:**
- `customer_billing_information` MCP tool: retrieves invoices, payment status, and aging data from SAP S/4HANA. Read-only.
- `contract_information` MCP tool: retrieves agreed payment terms and contract details from SAP S/4HANA. Read-only.

**Guardrails & fail-safes:**
- The agent must never modify invoices, contracts, or any financial records.
- The agent must never apply credits, write-offs, or payment arrangement changes.
- The agent must never initiate collections actions.
- Any request that falls outside the read-only review scope must be declined with a clear explanation.
- If data retrieval fails, the agent informs the specialist and does not fabricate information.

---

## Milestones

### M1: Customer Identified
- **Description:** The billing specialist has provided a valid customer identifier to initiate a review.
- **Achieved when:** A recognizable customer ID or name is received and resolved by the agent.
- **Log on achievement:** `M1.achieved: customer identified successfully`
- **Log on miss:** `M1.missed: customer identification failed or no customer provided`

### M2: Billing Data Retrieved
- **Description:** Current billing information has been successfully fetched for the customer.
- **Achieved when:** The `customer_billing_information` tool returns invoice and payment data without error.
- **Log on achievement:** `M2.achieved: billing data retrieved successfully`
- **Log on miss:** `M2.missed: billing data retrieval failed or skipped`

### M3: Contract Terms Retrieved
- **Description:** Contractual payment terms have been successfully fetched for the customer.
- **Achieved when:** The `contract_information` tool returns payment term data without error.
- **Log on achievement:** `M3.achieved: contract terms retrieved successfully`
- **Log on miss:** `M3.missed: contract terms retrieval failed or skipped`

### M4: Discrepancies Identified
- **Description:** The agent has compared billing behavior against contract terms and flagged relevant differences.
- **Achieved when:** A comparison has been completed and any discrepancies (or confirmation of alignment) are documented.
- **Log on achievement:** `M4.achieved: discrepancy analysis completed`
- **Log on miss:** `M4.missed: discrepancy analysis could not be completed`

### M5: Review Summary Produced
- **Description:** The agent has delivered a Customer Billing Review Summary with a justified recommendation.
- **Achieved when:** The summary is presented to the billing specialist, including findings and a recommendation.
- **Log on achievement:** `M5.achieved: customer billing review summary produced`
- **Log on miss:** `M5.missed: review summary was not produced`
