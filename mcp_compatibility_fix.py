#!/usr/bin/env python3
"""
MCP Compatibility Fix - Alternative tool definitions that might work better with Kiro.
"""

# This is a potential fix for the MCP validation issue
# We can try different approaches to make the tools more compatible

from mcp.server.fastmcp import FastMCP, Context
from pydantic import BaseModel
from typing import Optional
import asyncio


# Alternative approach 1: Try without explicit Context parameter
def create_alternative_tools(app: FastMCP):
    """Create alternative tool definitions that might be more compatible."""
    
    @app.tool()
    async def get_ess_status_alt(request_id: int) -> dict:
        """Alternative get_ess_status without Context parameter."""
        try:
            from erp_integration_mcp_server import get_ess_status, GetESSStatusInput, _get_rest_client
            
            # Clear cache and create input
            _get_rest_client.cache_clear()
            input_data = GetESSStatusInput(request_id=request_id)
            
            # Create mock context
            class MockContext:
                pass
            
            ctx = MockContext()
            result = await get_ess_status(input_data, ctx)
            
            # Return as dictionary for better compatibility
            return {
                "request_id": request_id,
                "status": result.status,
                "status_category": result.status_category,
                "is_terminal": result.is_terminal,
                "requires_action": result.requires_action,
                "percent_complete": result.percent_complete
            }
            
        except Exception as e:
            return {
                "request_id": request_id,
                "error": str(e),
                "status": "ERROR"
            }
    
    @app.tool()
    async def ping_alt() -> str:
        """Alternative ping without parameters."""
        try:
            from erp_integration_mcp_server import ERP_BASE_URL
            if not ERP_BASE_URL:
                return "pong (ERP not configured)"
            return f"pong ({ERP_BASE_URL})"
        except Exception as e:
            return f"pong (error: {e})"


# Alternative approach 2: Try with explicit parameter structure
def create_structured_tools(app: FastMCP):
    """Create tools with explicit parameter structure."""
    
    class ESSStatusRequest(BaseModel):
        request_id: int
    
    @app.tool()
    async def get_ess_status_structured(input: ESSStatusRequest, ctx: Context) -> dict:
        """Structured version of get_ess_status."""
        try:
            from erp_integration_mcp_server import get_ess_status, GetESSStatusInput, _get_rest_client
            
            _get_rest_client.cache_clear()
            input_data = GetESSStatusInput(request_id=input.request_id)
            result = await get_ess_status(input_data, ctx)
            
            return {
                "request_id": input.request_id,
                "status": result.status,
                "status_category": result.status_category,
                "is_terminal": result.is_terminal,
                "requires_action": result.requires_action,
                "percent_complete": result.percent_complete
            }
            
        except Exception as e:
            return {
                "request_id": input.request_id,
                "error": str(e),
                "status": "ERROR"
            }


if __name__ == "__main__":
    print("MCP Compatibility Testing")
    print("This script provides alternative tool definitions that might be more compatible with Kiro.")
    print("The main issue is likely a protocol version mismatch between FastMCP and Kiro's MCP client.")
    print("\nRecommendations:")
    print("1. Restart the MCP server to pick up changes")
    print("2. Check if Kiro needs to reconnect to the MCP server")
    print("3. The enhanced functionality works correctly - the issue is just with MCP protocol compatibility")