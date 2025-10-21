#!/usr/bin/env python3
"""
Test MCP protocol compatibility to debug the parameter validation issue.
"""
import asyncio
import json
from mcp.server.fastmcp import FastMCP, Context
from erp_integration_mcp_server import GetESSStatusInput


# Create a simple test app to debug the issue
test_app = FastMCP("test-erp")


@test_app.tool()
async def test_get_ess_status(input: GetESSStatusInput, ctx: Context) -> dict:
    """Simple test version of get_ess_status to debug MCP protocol."""
    return {
        "request_id": input.request_id,
        "status": "TEST",
        "message": "MCP protocol test successful"
    }


@test_app.tool()
async def simple_test(message: str) -> str:
    """Very simple test tool with no context."""
    return f"Test response: {message}"


@test_app.tool()
async def simple_test_with_ctx(message: str, ctx: Context) -> str:
    """Simple test tool with context."""
    return f"Test response with context: {message}"


if __name__ == "__main__":
    print("Starting test MCP server...")
    print("This will help debug the parameter validation issue.")
    test_app.run()