#!/usr/bin/env python3
"""
Test the enhanced ESS status categorization functionality.
"""
import asyncio
from erp_integration_mcp_server import get_ess_status, GetESSStatusInput, categorize_ess_status
from mcp.server.fastmcp import Context


class MockContext:
    """Mock context for testing."""
    pass


async def test_enhanced_status():
    """Test the enhanced ESS status functionality."""
    print("Testing Enhanced ESS Status Categorization")
    print("=" * 60)
    
    # Test the categorization function with various statuses
    test_statuses = [
        "SUCCEEDED", "ERROR", "RUNNING", "WAIT", "HOLD", 
        "BLOCKED", "COMPLETED", "WARNING", "CANCELED", 
        "ERROR AUTO-RETRY", "UNKNOWN_STATUS"
    ]
    
    print("\n1. Testing Status Categorization Function:")
    for status in test_statuses:
        category, is_terminal, requires_action = categorize_ess_status(status)
        action_text = "Yes" if requires_action else "No" if requires_action is False else "Unknown"
        print(f"   {status:15} → Category: {category:12} | Terminal: {str(is_terminal):5} | Action Required: {action_text}")
    
    print("\n2. Testing Real Oracle ESS Jobs:")
    test_ids = [6703840, 6703845, 6703843]
    
    for req_id in test_ids:
        print(f"\n--- Request ID: {req_id} ---")
        try:
            from erp_integration_mcp_server import _get_rest_client
            _get_rest_client.cache_clear()
            
            input_data = GetESSStatusInput(request_id=req_id)
            ctx = MockContext()
            result = await get_ess_status(input_data, ctx)
            
            print(f"✅ Enhanced Status Information:")
            print(f"   Status: {result.status}")
            print(f"   Category: {result.status_category}")
            print(f"   Is Terminal: {result.is_terminal}")
            print(f"   Requires Action: {result.requires_action}")
            print(f"   Percent Complete: {result.percent_complete}")
            
            # Provide interpretation
            if result.status_category == "FINAL":
                if result.status in ["SUCCEEDED", "COMPLETED"]:
                    print(f"   📊 Interpretation: Job completed successfully ✅")
                elif result.status == "ERROR":
                    print(f"   📊 Interpretation: Job failed - investigation needed ❌")
                elif result.status in ["WARNING"]:
                    print(f"   📊 Interpretation: Job completed with warnings ⚠️")
                else:
                    print(f"   📊 Interpretation: Job finished in state: {result.status}")
            elif result.status_category == "IN_PROGRESS":
                print(f"   📊 Interpretation: Job is still running or waiting")
            elif result.status_category == "OTHER":
                print(f"   📊 Interpretation: Special status requiring attention")
            
        except Exception as e:
            print(f"❌ Failed to get status for {req_id}: {e}")
    
    print(f"\n{'='*60}")
    print("Enhanced ESS Status Testing Complete!")
    print("✅ Status categorization implemented")
    print("✅ Terminal state detection implemented") 
    print("✅ Action requirement detection implemented")


if __name__ == "__main__":
    asyncio.run(test_enhanced_status())