# Customer Billing Review Agent

Barton Industrial Supply — AI agent for billing specialists to review customer accounts by comparing billing and contract information.

## Business challenge

Barton Industrial Supply sells equipment and spare parts to business customers. Billing specialists need to understand whether a customer's current payment behavior matches the agreed payment terms. Today, billing and contract information must be checked in separate systems, making the review time-consuming and error-prone. Barton wants an AI agent that brings this information together, highlights relevant differences, and helps billing specialists identify what requires attention — while remaining strictly read-only.

## Business Goals & Success Criteria

| Metric | Baseline | Target | Timeline | Process / Capability | Source |
|--------|----------|--------|----------|----------------------|--------|
| Customer account review time | 30 min | 3 min | — | Customer Billing Review | user |

## Key Milestones

1. **Customer Identified** — Billing specialist provides a customer ID or name to initiate a review.
2. **Billing Data Retrieved** — Agent successfully fetches current billing and invoice information for the customer.
3. **Contract Terms Retrieved** — Agent successfully fetches the agreed payment terms from the customer's contract.
4. **Discrepancies Identified** — Agent compares billing behavior against contract terms and flags relevant differences.
5. **Review Summary Produced** — Agent delivers a Customer Billing Review Summary with a justified recommendation.

## Business Architecture (RBA)

### End-to-End Process

Lead to Cash (wholesale distribution)

### Process Hierarchy

```
Lead to Cash (wholesale distribution)
└── Invoice to Cash (physical products and services)
    └── Manage customer invoices (physical products and services) [BPS-363_002]
        └── Prepare billing data
        └── Compare payment behavior against contract payment terms
        └── Identify billing discrepancies requiring attention
```

### Summary

The customer billing review challenge maps to the "Lead to Cash (wholesale distribution)" E2E process, specifically the "Invoice to Cash" phase, where billing data preparation and customer invoice management are the core activities.

## Fit Gap Analysis

| Requirement (business) | Standard asset(s) found | API ORD ID | MCP Server ORD ID | MCP Server Version | Webhook API ORD ID | Data Product ORD ID | Gap? | Notes / assumptions |
|------------------------|------------------------|------------|-------------------|--------------------|--------------------|---------------------|------|---------------------|
| Retrieve current customer billing information (invoices, payment status) | SAP S/4HANA Cloud — Customer Invoice Processing, Billing Data Management | `sap.s4:apiResource:CE_BILLINGDOCUMENT_0001:v1` | — | — | — | — | Yes | No pre-built MCP server; custom MCP tool required for billing data retrieval |
| Retrieve contractual payment terms for a customer | SAP S/4HANA Cloud — Contract Accounting Business Partner Payment | `sap.s4:apiResource:API_CABUSPARTPAYMENT_0002:v2` | — | — | — | — | Yes | No pre-built MCP server; custom MCP tool required for contract payment terms |
| Compare billing behavior vs. contract terms and flag discrepancies | SAP S/4HANA Cloud — Sales Analytics, Billing Data Management | — | — | — | — | — | Yes | Agent reasoning layer performs comparison; no standard tool covers AI-driven diff |
| Decline out-of-scope requests (modifications, write-offs, collections) | — | — | — | — | — | — | No | Enforced via agent system prompt and scope guardrails |

### Key findings

- SAP S/4HANA Cloud (Public or Private Edition) provides the core capabilities for billing data management and customer invoice processing.
- No pre-built MCP servers exist for the identified billing or contract APIs; custom MCP tools must be built wrapping `CE_BILLINGDOCUMENT_0001` and `API_CABUSPARTPAYMENT_0002`.
- The agent must use two distinct capabilities: **Customer Billing Information** (billing/invoices) and **Contract Information** (payment terms), combining them for full reviews.
- The agent is strictly read-only; all write, credit, collections, and modification actions are out of scope and must be declined.
- The solution fits the "AI Agent" category — the agent reasons dynamically over retrieved data, combining or using each capability independently based on the nature of the request.

## Recommendations

### Customer Billing Review Agent — Python AI Agent on SAP BTP

#### Executive Summary

Read-only AI agent combining billing and contract data for instant specialist review.

#### Recommended Solution

A Python-based AI agent (A2A protocol) deployed on SAP BTP, using two MCP tools wrapping SAP S/4HANA Cloud APIs: one for **Customer Billing Information** (billing documents, payment status) and one for **Contract Information** (payment terms). The agent handles billing-only, contract-only, and combined review requests. For full reviews, it compares both data sources, identifies discrepancies, and produces a Customer Billing Review Summary with a justified recommendation. Out-of-scope requests are declined clearly.

#### Recommended solution category

AI Agent

#### Intent fit

92%
