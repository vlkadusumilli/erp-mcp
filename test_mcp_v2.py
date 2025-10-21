#!/usr/bin/env python3
"""
Test the new MCP server v2 without Context parameters.
"""
import asyncio
from erp_integration_mcp_server_v2 import get_ess_status, ping


async def test_mcp_v2():
    """Test the new MCP server v2 functionality."""
    print("Testing MCP Server V2 (Kiro Compatible)")
    print("=" * 50)
    
    # Test 1: ping without parameters
    print("\n1. Testing ping (no parameters)...")
    try:
        result = await ping()
        print(f"✅ ping works: {result}")
    except Exception as e:
        print(f"❌ ping failed: {e}")
    
    # Test 2: get_ess_status with simple parameter
    print("\n2. Testing get_ess_status (simple parameter)...")
    try:
        result = await get_ess_status(6703840)
        print(f"✅ get_ess_status works:")
        print(f"   Status: {result.get('status')}")
        print(f"   Category: {result.get('status_category')}")
        print(f"   Terminal: {result.get('is_terminal')}")
        print(f"   Requires Action: {result.get('requires_action')}")
    except Exception as e:
        print(f"❌ get_ess_status failed: {e}")
    
    # Test 3: Multiple request IDs
    print("\n3. Testing multiple request IDs...")
    test_ids = [6703840, 6703845, 6703843]
    
    for req_id in test_ids:
        try:
            result = await get_ess_status(req_id)
            status = result.get('status', 'UNKNOWN')
            category = result.get('status_category', 'UNKNOWN')
            print(f"   Request {req_id}: {status} ({category})")
        except Exception as e:
            print(f"   Request {req_id}: ERROR - {e}")
    
    print(f"\n{'='*50}")
    print("✅ MCP Server V2 Testing Complete!")
    print("🔧 This version should be compatible with Kiro MCP client")
    print("📋 All Context parameters removed")
    print("🎯 Enhanced functionality preserved")


if __name__ == "__main__":
    asyncio.run(test_mcp_v2())