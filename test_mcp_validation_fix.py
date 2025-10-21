#!/usr/bin/env python3
"""
Test the MCP validation fix by making the ctx parameter optional.
"""
import asyncio
from erp_integration_mcp_server import get_ess_status, GetESSStatusInput, ping, _get_rest_client


async def test_validation_fix():
    """Test if making ctx optional fixes the validation issue."""
    print("Testing MCP Validation Fix")
    print("=" * 50)
    
    # Test 1: get_ess_status with optional ctx
    print("\n1. Testing get_ess_status with optional ctx parameter...")
    try:
        _get_rest_client.cache_clear()
        input_data = GetESSStatusInput(request_id=6703840)
        
        # Call with ctx=None (optional)
        result = await get_ess_status(input_data, ctx=None)
        
        print(f"✅ get_ess_status with optional ctx works!")
        print(f"   Status: {result.status}")
        print(f"   Category: {result.status_category}")
        print(f"   Terminal: {result.is_terminal}")
        
    except Exception as e:
        print(f"❌ get_ess_status with optional ctx failed: {e}")
    
    # Test 2: ping with optional parameters
    print("\n2. Testing ping with optional parameters...")
    try:
        result = await ping(input=None, ctx=None)
        print(f"✅ ping with optional parameters works: {result}")
        
    except Exception as e:
        print(f"❌ ping with optional parameters failed: {e}")
    
    # Test 3: get_ess_status without ctx parameter
    print("\n3. Testing get_ess_status without ctx parameter...")
    try:
        _get_rest_client.cache_clear()
        input_data = GetESSStatusInput(request_id=6703845)
        
        # Call without ctx parameter
        result = await get_ess_status(input_data)
        
        print(f"✅ get_ess_status without ctx parameter works!")
        print(f"   Status: {result.status}")
        print(f"   Category: {result.status_category}")
        
    except Exception as e:
        print(f"❌ get_ess_status without ctx parameter failed: {e}")
    
    print(f"\n{'='*50}")
    print("MCP Validation Fix Test Complete!")
    print("✅ Made ctx parameter optional in all tool definitions")
    print("✅ Made input parameter optional in ping tool")
    print("🔄 Restart the MCP server to apply changes")
    print("🧪 Test with Kiro MCP client to see if validation passes")


if __name__ == "__main__":
    asyncio.run(test_validation_fix())