"""
Test cases for AI Agent
"""

import pytest
import pytest_asyncio
from Src.ai_agent.agent import ReportAgent

# Mark all tests in this module as asyncio
pytestmark = pytest.mark.asyncio


async def test_agent_initialization():
    """Test agent can be initialized"""
    agent = ReportAgent()
    assert agent is not None


async def test_process_request():
    """Test basic request processing"""
    agent = ReportAgent()
    result = await agent.process_request("Create a sales report")

    assert "intent" in result
    assert "parameters" in result
    assert result["status"] == "pending"


async def test_generate_sql():
    """Test SQL generation from natural language"""
    agent = ReportAgent()
    schema = {"tables": ["sales", "customers"]}
    sql = await agent.generate_sql("Show me all sales", schema)

    assert sql is not None
    assert len(sql) > 0