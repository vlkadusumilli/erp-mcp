#!/usr/bin/env python3
"""
Get detailed log information for the failed ESS request 6703843.
"""
import asyncio
import json
from erp_integration_mcp_server import _get_rest_client, GetESSStatusInput, get_ess_status
from mcp.server.fastmcp import Context


class MockContext:
    """Mock context for testing."""
    pass


async def get_detailed_log_for_failed_request():
    """Get comprehensive log information for request ID 6703843."""
    request_id = 6703843
    
    print("=" * 80)
    print(f"DETAILED LOG ANALYSIS FOR FAILED REQUEST: {request_id}")
    print("=" * 80)
    
    try:
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # Get raw Oracle response
        print("\n1. RAW ORACLE RESPONSE:")
        print("-" * 40)
        async with client:
            raw_result = await client.get_with_finder("ESSJobStatusRF", requestId=request_id)
            print(json.dumps(raw_result, indent=2))
        
        # Get processed result with enhanced information
        print(f"\n2. PROCESSED STATUS INFORMATION:")
        print("-" * 40)
        _get_rest_client.cache_clear()
        input_data = GetESSStatusInput(request_id=request_id)
        ctx = MockContext()
        processed_result = await get_ess_status(input_data, ctx)
        
        print(f"Status: {processed_result.status}")
        print(f"Category: {processed_result.status_category}")
        print(f"Is Terminal: {processed_result.is_terminal}")
        print(f"Requires Action: {processed_result.requires_action}")
        print(f"Percent Complete: {processed_result.percent_complete}")
        
        # Analyze the failure
        print(f"\n3. FAILURE ANALYSIS:")
        print("-" * 40)
        
        if processed_result.status == "ERROR":
            print("✅ Status correctly identified as ERROR")
            print("📋 This indicates the ESS job failed during execution")
            print("⚠️  Investigation needed to determine root cause")
            
            # Check if there are additional error details in the raw response
            if isinstance(raw_result, dict) and "items" in raw_result:
                item = raw_result["items"][0] if raw_result["items"] else {}
                
                print(f"\n4. ADDITIONAL ERROR DETAILS:")
                print("-" * 40)
                
                # Look for error-related fields
                error_fields = [
                    "StatusCode", "ErrorCode", "ErrorMessage", "Comments", 
                    "ProcessName", "JobName", "ParameterList"
                ]
                
                for field in error_fields:
                    value = item.get(field)
                    if value:
                        print(f"{field}: {value}")
                
                # Check for any non-null fields that might contain error info
                print(f"\nALL NON-NULL FIELDS:")
                for key, value in item.items():
                    if value is not None and value != "":
                        print(f"  {key}: {value}")
        
        # Get job submission details if available
        print(f"\n5. JOB SUBMISSION CONTEXT:")
        print("-" * 40)
        print("This request ID was created during our testing of:")
        print("- ImportBulkData operation")
        print("- Job: AutoInvoiceImportEss")
        print("- Package: oracle/apps/ess/financials/receivables/transactions/autoInvoices")
        print("- Test data: Receivables CSV with bulk import test data")
        
        # Recommendations
        print(f"\n6. TROUBLESHOOTING RECOMMENDATIONS:")
        print("-" * 40)
        print("1. Check Oracle ERP logs for detailed error messages")
        print("2. Verify the input data format matches Oracle's requirements")
        print("3. Ensure the user has proper privileges for the AutoInvoice import")
        print("4. Check if there are data validation errors in the CSV")
        print("5. Review Oracle Fusion documentation for AutoInvoiceImportEss job")
        
    except Exception as e:
        print(f"❌ Error getting detailed log: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(get_detailed_log_for_failed_request())