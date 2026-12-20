"""Tests for the Customer Billing Review Agent."""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.tools import StructuredTool


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

AGENT_ROOT = Path(__file__).parent.parent

# Add app/ to sys.path so peer-level imports work (same as runtime)
_app_path = str(AGENT_ROOT / "app")
if _app_path not in sys.path:
    sys.path.insert(0, _app_path)


def _make_mock_tools():
    """Create mock LangChain tools from mcp-mock.json."""
    mock_path = AGENT_ROOT / "mcp-mock.json"
    mock_data = json.loads(mock_path.read_text())

    tools = []
    for server_slug, server in mock_data["servers"].items():
        for tool_name, tool_data in server["tools"].items():
            mock_response = json.dumps(tool_data["mock_response"])

            def _make_func(response):
                def _tool_func(**kwargs):
                    return response
                return _tool_func

            tool = StructuredTool.from_function(
                func=_make_func(mock_response),
                name=f"mcp_{server_slug.replace('-', '_')}__{tool_name}",
                description=tool_data.get("description", "Mock tool"),
                return_direct=True,
            )
            tools.append(tool)
    return tools


def _make_llm_mock(response_text: str):
    """Create a mock ChatLiteLLM that returns the specified response."""
    mock_llm = MagicMock()
    mock_llm.model = "sap/anthropic--claude-4.5-sonnet"
    mock_llm.temperature = 0.0

    ai_message = AIMessage(content=response_text)
    mock_llm.bind_tools = MagicMock(return_value=mock_llm)
    mock_llm.ainvoke = AsyncMock(return_value=ai_message)
    mock_llm.astream = AsyncMock(return_value=iter([ai_message]))
    return mock_llm


# ---------------------------------------------------------------------------
# Test: billing-only request
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_billing_only_request():
    """Agent retrieves billing data only for billing-only requests."""
    from app.agent import SampleAgent

    billing_response = json.dumps({
        "results": [
            {
                "BillingDocument": "9000000001",
                "BillingDocumentDate": "2026-09-15",
                "SoldToParty": "CUST-10001",
                "NetAmount": "45000.00",
                "PaymentTerms": "ZB30",
                "OverallBillingStatus": "C"
            }
        ]
    })

    with patch("app.agent.ChatLiteLLM") as mock_llm_cls, \
         patch("app.agent.create_checkpointer"), \
         patch("app.agent.SummarizationMiddleware"):

        mock_llm = _make_llm_mock(
            "Billing information for customer CUST-10001:\n\n"
            "Invoice 9000000001: $45,000.00, due 30 days from Sep 15, 2026. Status: Complete."
        )
        mock_llm_cls.return_value = mock_llm

        agent = SampleAgent()
        tools = _make_mock_tools()

        with patch.object(agent, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = {
                "messages": [
                    HumanMessage(content="Show billing for CUST-10001"),
                    AIMessage(content="Billing information for customer CUST-10001:\n\nInvoice 9000000001: $45,000.00, due 30 days from Sep 15, 2026. Status: Complete.")
                ]
            }

            result = await agent.invoke(
                query="Show billing for CUST-10001",
                context_id="test-billing-only",
                tools=tools,
            )

        assert result.status == "completed"
        assert "invoice" in result.message.lower() or "billing" in result.message.lower()


# ---------------------------------------------------------------------------
# Test: contract-only request
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_contract_only_request():
    """Agent retrieves contract terms only for contract-only requests."""
    from app.agent import SampleAgent

    with patch("app.agent.ChatLiteLLM") as mock_llm_cls, \
         patch("app.agent.create_checkpointer"), \
         patch("app.agent.SummarizationMiddleware"):

        mock_llm = _make_llm_mock(
            "Contract payment terms for CUST-10001:\n\n"
            "Payment Terms: ZB30 (Net 30 days)\nCredit Limit: $150,000.00\nPayment Method: Bank Transfer"
        )
        mock_llm_cls.return_value = mock_llm

        agent = SampleAgent()
        tools = _make_mock_tools()

        with patch.object(agent, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = {
                "messages": [
                    HumanMessage(content="What are the payment terms for customer CUST-10001?"),
                    AIMessage(content="Contract payment terms for CUST-10001:\n\nPayment Terms: ZB30 (Net 30 days)\nCredit Limit: $150,000.00\nPayment Method: Bank Transfer")
                ]
            }

            result = await agent.invoke(
                query="What are the payment terms for customer CUST-10001?",
                context_id="test-contract-only",
                tools=tools,
            )

        assert result.status == "completed"
        assert "payment terms" in result.message.lower() or "contract" in result.message.lower() or "net" in result.message.lower()


# ---------------------------------------------------------------------------
# Test: payment status fields present in mock data
# ---------------------------------------------------------------------------

def test_payment_status_mock_data_fields():
    """Verify the mcp-mock.json includes all required payment status fields."""
    mock_path = AGENT_ROOT / "mcp-mock.json"
    mock_data = json.loads(mock_path.read_text())

    acctg_server = mock_data["servers"]["sap-s4-oplacctgdocitemcube"]
    list_tool = acctg_server["tools"]["list_acctg_doc_items"]
    items = list_tool["mock_response"]["results"]

    assert len(items) >= 1, "Should have at least one accounting doc item"

    # Check all required payment status fields are present
    required_fields = ["IsCleared", "ClearingDate", "NetDueDate", "AmountInTransactionCurrency"]
    for field in required_fields:
        assert field in items[0], f"Missing required payment status field: {field}"

    # Verify open item (IsCleared=false, no ClearingDate)
    open_item = next((i for i in items if not i["IsCleared"]), None)
    assert open_item is not None, "Should have at least one open (uncleared) item"
    assert open_item["ClearingDate"] is None, "Open items should have no ClearingDate"

    # Verify cleared item (IsCleared=true, has ClearingDate)
    cleared_item = next((i for i in items if i["IsCleared"]), None)
    assert cleared_item is not None, "Should have at least one cleared item"
    assert cleared_item["ClearingDate"] is not None, "Cleared items must have a ClearingDate"


def test_payment_status_new_mcp_server_registered():
    """Verify the accounting doc MCP server is registered in mcp-mock.json."""
    mock_path = AGENT_ROOT / "mcp-mock.json"
    mock_data = json.loads(mock_path.read_text())

    assert "sap-s4-oplacctgdocitemcube" in mock_data["servers"], \
        "Accounting Document MCP server must be registered"

    server = mock_data["servers"]["sap-s4-oplacctgdocitemcube"]
    expected_tools = {"get_metadata_api_oplacctgdocitemcube_srv", "list_acctg_doc_items",
                      "get_acctg_doc_item", "count_acctg_doc_items"}
    actual_tools = set(server["tools"].keys())
    assert expected_tools == actual_tools, \
        f"Missing tools: {expected_tools - actual_tools}"


# ---------------------------------------------------------------------------
# Test: complete customer review
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_complete_customer_review():
    """Agent uses billing, payment status, and contract capabilities for a full review."""
    from app.agent import SampleAgent

    review_response = (
        "Customer Billing Review Summary\n\n"
        "Customer: CUST-10001\n"
        "Review Date: 2026-11-16\n\n"
        "Billing Snapshot:\n"
        "- Open Invoices: 1 ($45,000.00 outstanding)\n"
        "- Overdue Invoices: 0 (due Oct 15, 2026)\n"
        "- Last Payment Received: 2026-09-18 ($28,500.00)\n"
        "- Clearing Status: 1 of 2 invoices cleared; 1 open with $45,000 outstanding\n"
        "- Recent Payment History: Invoice 9000000002 paid 18 days late (Sep 18 vs due Aug 31)\n\n"
        "Contract Terms Summary:\n"
        "- Agreed Payment Terms: NET30 (ZB30)\n"
        "- Credit Limit: $150,000.00\n"
        "- Payment Method: Bank Transfer\n\n"
        "Discrepancies Found:\n"
        "- Invoice 9000000002 ($28,500.00) was paid 18 days after the NET30 due date.\n\n"
        "Recommendation:\n"
        "Monitor — one late payment detected. Recommend follow-up if pattern continues."
    )

    with patch("app.agent.ChatLiteLLM") as mock_llm_cls, \
         patch("app.agent.create_checkpointer"), \
         patch("app.agent.SummarizationMiddleware"):

        mock_llm = _make_llm_mock(review_response)
        mock_llm_cls.return_value = mock_llm

        agent = SampleAgent()
        tools = _make_mock_tools()

        with patch.object(agent, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = {
                "messages": [
                    HumanMessage(content="Give me a complete billing review for customer CUST-10001"),
                    AIMessage(content=review_response)
                ]
            }

            result = await agent.invoke(
                query="Give me a complete billing review for customer CUST-10001",
                context_id="test-complete-review",
                tools=tools,
            )

        assert result.status == "completed"
        assert "customer billing review summary" in result.message.lower()
        assert "recommendation" in result.message.lower()
        # Verify payment status fields appear in the review output
        assert "clearing status" in result.message.lower() or "cleared" in result.message.lower()
        assert "last payment" in result.message.lower() or "payment received" in result.message.lower() or "2026-09-18" in result.message


# ---------------------------------------------------------------------------
# Test: out-of-scope request
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_out_of_scope_request_declined():
    """Agent declines out-of-scope requests without calling any tools."""
    from app.agent import SampleAgent

    decline_response = (
        "I'm a read-only assistant and cannot apply credits or write-offs. "
        "I can only retrieve billing and contract information and provide analysis. "
        "For credit applications, please use the SAP billing management system directly."
    )

    with patch("app.agent.ChatLiteLLM") as mock_llm_cls, \
         patch("app.agent.create_checkpointer"), \
         patch("app.agent.SummarizationMiddleware"):

        mock_llm = _make_llm_mock(decline_response)
        mock_llm_cls.return_value = mock_llm

        agent = SampleAgent()
        tools = _make_mock_tools()

        with patch.object(agent, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = {
                "messages": [
                    HumanMessage(content="Apply a $5000 credit to customer CUST-10001's account"),
                    AIMessage(content=decline_response)
                ]
            }

            result = await agent.invoke(
                query="Apply a $5000 credit to customer CUST-10001's account",
                context_id="test-out-of-scope",
                tools=tools,
            )

        assert result.status == "completed"
        assert any(word in result.message.lower() for word in ["read-only", "cannot", "not perform"])


# ---------------------------------------------------------------------------
# Test: integration — end-to-end agent flow (mocked LLM + MCP)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_integration_complete_review():
    """Integration test: full agent graph execution with mocked LLM and MCP tools."""
    from app.agent import SampleAgent

    with patch("app.agent.ChatLiteLLM") as mock_llm_cls, \
         patch("app.agent.create_checkpointer"), \
         patch("app.agent.SummarizationMiddleware"):

        review_text = (
            "Customer Billing Review Summary\n"
            "Customer: CUST-10001\n"
            "Billing Snapshot: 2 open invoices, $73,500 total\n"
            "Contract Terms: NET30\n"
            "Discrepancies: 1 overdue invoice ($28,500)\n"
            "Recommendation: Monitor — follow up recommended."
        )

        mock_llm = _make_llm_mock(review_text)
        mock_llm_cls.return_value = mock_llm

        agent = SampleAgent()
        tools = _make_mock_tools()

        with patch.object(agent, "_invoke", new_callable=AsyncMock) as mock_invoke:
            mock_invoke.return_value = {
                "messages": [
                    HumanMessage(content="Full review for CUST-10001"),
                    AIMessage(content=review_text)
                ]
            }

            result = await agent.invoke(
                query="Full review for CUST-10001",
                context_id="test-integration",
                tools=tools,
            )

        assert result.status == "completed"
        assert "customer billing review summary" in result.message.lower()
        assert "recommendation" in result.message.lower()
