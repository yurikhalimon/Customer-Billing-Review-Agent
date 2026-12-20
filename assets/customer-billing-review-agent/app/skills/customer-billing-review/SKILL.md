---
name: customer-billing-review
description: Multi-step workflow for complete customer billing review — combines billing and contract data to identify payment discrepancies and produce a Customer Billing Review Summary
---

# Customer Billing Review Workflow

## When to Use This Skill

Load this skill when the user requests a complete customer account review that requires comparing billing behavior against contract payment terms. Also load it for any request that involves identifying payment discrepancies or producing a Customer Billing Review Summary.

Do NOT load this skill for:
- Billing-only requests (invoices, payment status, aging) — respond directly from billing tool results.
- Contract-only requests (payment terms, credit limits) — respond directly from contract tool results.

## Decision Guide: Which Capability to Use

| User Request Type | Capabilities to Use |
|-------------------|---------------------|
| Show invoices / payment status / aging | Customer Billing Information + Payment Status |
| Show payment terms / contract details | Contract Information only |
| Full account review / compare behavior vs. terms | All three capabilities — follow steps below |
| Modify invoice / apply credit / initiate collections | Decline — out of scope |

## Available Capabilities

| Capability | MCP Tools | What It Provides |
|---|---|---|
| **Customer Billing Information** | `list_billingdocument_for_sap_self`, `get_billingdocument_for_sap_self` | Invoice headers, billing dates, amounts, payment terms code, accounting document reference |
| **Payment Status** | `list_acctg_doc_items`, `get_acctg_doc_item` | Clearing status (`IsCleared`), clearing date (`ClearingDate`), net due date (`NetDueDate`), outstanding amount (`AmountInTransactionCurrency`), late payment reason (`LatePaymentReason`), dunning status |
| **Contract Information** | Contract payment tools | Agreed payment terms, credit limit, special arrangements |

## Complete Review Instructions

### Step 1: Retrieve Billing Data
- Use the **Customer Billing Information** tools to retrieve billing documents for the customer (filter by `SoldToParty` or `PayerParty`).
- Collect: billing document numbers, billing dates, gross amounts, `CustomerPaymentTerms` code, `AccountingDocument` reference.
- If no billing documents found, note this clearly in the summary.

### Step 1b: Retrieve Payment Status for Each Billing Document
- Use the **Payment Status** tools (`list_acctg_doc_items`) to look up the accounting document items.
- Filter by `BillingDocument` or use the `AccountingDocument` reference from Step 1.
- Collect for each item:
  - `IsCleared` — whether the invoice has been paid (true = cleared/paid, false = open)
  - `ClearingDate` — the date payment was received (only populated when `IsCleared = true`)
  - `NetDueDate` — the date payment was due; compare with today to calculate days overdue
  - `AmountInTransactionCurrency` — the transaction amount (positive = receivable, negative = cleared)
  - `LatePaymentReason` — reason code if payment was late
  - `PaymentBlockingReason` — any block on the item
- If no accounting document items found for a billing document, note this as unposted.

### Step 2: Retrieve Contract Terms
- Use the Contract Information tool to retrieve the customer's agreed payment terms.
- Collect: payment terms code (e.g., NET30, NET60), credit limit, payment method, and any special arrangements.
- If no contract information found, note this clearly in the summary.

### Step 3: Compare and Identify Discrepancies
Compare billing behavior against contract terms. Use the Payment Status data (Step 1b) to determine actual payment behavior. Flag the following as discrepancies:

| Discrepancy Type | How to Detect |
|------------------|---------------|
| Late payment | `IsCleared = true` but `ClearingDate` > `NetDueDate` |
| Overdue invoice | `IsCleared = false` and `NetDueDate` < today |
| Pattern of delay | 2 or more invoices where `ClearingDate` > `NetDueDate` |
| Payment terms mismatch | Payment behavior (average days to clear) does not match the agreed NET days from contract |
| Credit limit concern | Sum of open (`IsCleared = false`) `AmountInTransactionCurrency` approaching or exceeding credit limit |

**Aging Calculation:** Days overdue = today's date minus `NetDueDate` (for open items only).

If billing behavior aligns with contract terms, confirm alignment explicitly.

### Step 4: Produce Customer Billing Review Summary

Use the following format for the summary:

---
**Customer Billing Review Summary**

**Customer:** [Customer ID / Name]
**Review Date:** [Today's date]

**Billing Snapshot:**
- Open Invoices: [count and total outstanding amount — from `IsCleared = false` items]
- Overdue Invoices: [count, total amount, average days overdue — from open items where `NetDueDate` < today]
- Last Payment Received: [date from most recent `ClearingDate`]
- Clearing Status: [e.g., "4 of 6 invoices cleared; 2 open with $X outstanding"]
- Recent Payment History: [brief pattern — e.g., "3 of last 5 invoices paid late (avg 12 days after due date)"]

**Contract Terms Summary:**
- Agreed Payment Terms: [e.g., NET30]
- Credit Limit: [amount if available]
- Special Terms: [if any]

**Discrepancies Found:**
[List each discrepancy with a brief description. If none, state: "No discrepancies identified — payment behavior aligns with contract terms."]

**Recommendation:**
[One of the following, with justification:]
- No action required — payment behavior is consistent with agreed terms.
- Monitor — minor delays observed; recommend follow-up if pattern continues.
- Review required — significant discrepancies found; recommend specialist review and contact with customer.
- Escalate — critical overdue amounts or breach of contract terms; recommend immediate action.

---

## Out-of-Scope Request Handling

If the user asks to:
- Modify or cancel an invoice
- Apply a credit or write-off
- Change payment terms or arrangements
- Initiate collections or dunning actions

Respond with:
> "I'm a read-only assistant and cannot perform that action. I can only retrieve billing and contract information and provide an analysis. For [the requested action], please use [the appropriate system/process] directly."
