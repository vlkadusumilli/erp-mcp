#!/usr/bin/env python3
"""
Direct test of MCP tools to debug the parameter validation issue.
"""
import asyncio
from erp_integration_mcp_server import get_ess_status, GetESSStatusInput
from mcp.server.fastmcp import Context


class MockContext:
    """Mock context for testing."""
    pass


async def test_get_ess_status_direct():
    """Test get_ess_status directly to see if it works."""
    print("Testing get_ess_status directly...")
    
    try:
        # Import the REST client to get raw response
        from erp_integration_mcp_server import _get_rest_client
        import json
        
        # Clear cache and get fresh client
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # Make the raw HTTP request to see the full Oracle response
        async with client:
            result = await client.get_with_finder("ESSJobStatusRF", requestId=6703840)
            
            print(f"✅ Raw Oracle Response:")
            print(json.dumps(result, indent=2))
        
        print("\n" + "="*60)
        
        # Test multiple request IDs to verify the fix
        test_ids = [6703840, 6703845, 6703843]
        
        for req_id in test_ids:
            print(f"\n--- Testing Request ID: {req_id} ---")
            _get_rest_client.cache_clear()
            input_data = GetESSStatusInput(request_id=req_id)
            ctx = MockContext()
            processed_result = await get_ess_status(input_data, ctx)
            
            print(f"✅ Request ID {req_id}:")
            print(f"   Status: {processed_result.status}")
            print(f"   Percent Complete: {processed_result.percent_complete}")
        
    except Exception as e:
        print(f"❌ Direct call failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_get_ess_status_direct())