#!/usr/bin/env python3
"""
Get detailed execution logs for failed ESS request using ESSJobExecutionDetailsRF finder.
"""
import asyncio
import json
from erp_integration_mcp_server import _get_rest_client


async def get_ess_execution_details(request_id: int, file_type: str = "log"):
    """
    Get ESS job execution details using ESSJobExecutionDetailsRF finder.
    
    Args:
        request_id: The ESS job request ID
        file_type: Type of file to retrieve ("log" or "out")
    """
    print(f"Getting ESS execution details for request {request_id} (file_type: {file_type})")
    print("=" * 80)
    
    try:
        # Clear cache and get fresh client
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # Use ESSJobExecutionDetailsRF finder
        # URL format: ?finder=ESSJobExecutionDetailsRF;requestId=6703843,fileType=log
        async with client:
            result = await client.get_with_finder(
                "ESSJobExecutionDetailsRF", 
                requestId=request_id,
                fileType=file_type
            )
            
            print(f"✅ ESS Execution Details Response:")
            print(json.dumps(result, indent=2))
            
            return result
            
    except Exception as e:
        print(f"❌ Error getting ESS execution details: {e}")
        return None


async def get_comprehensive_failure_analysis(request_id: int):
    """Get comprehensive failure analysis for the failed ESS job."""
    print(f"COMPREHENSIVE FAILURE ANALYSIS FOR REQUEST {request_id}")
    print("=" * 80)
    
    # 1. Get basic job status first
    print("\n1. BASIC JOB STATUS:")
    print("-" * 40)
    try:
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        async with client:
            status_result = await client.get_with_finder("ESSJobStatusRF", requestId=request_id)
            print("Basic Status:")
            print(json.dumps(status_result, indent=2))
    except Exception as e:
        print(f"Error getting basic status: {e}")
    
    # 2. Get execution details - log file
    print(f"\n2. EXECUTION DETAILS - LOG FILE:")
    print("-" * 40)
    log_details = await get_ess_execution_details(request_id, "log")
    
    # 3. Get execution details - output file
    print(f"\n3. EXECUTION DETAILS - OUTPUT FILE:")
    print("-" * 40)
    out_details = await get_ess_execution_details(request_id, "out")
    
    # 4. Try to get general execution details (different endpoint)
    print(f"\n4. GENERAL EXECUTION DETAILS:")
    print("-" * 40)
    try:
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # Try the alternative endpoint mentioned in the documentation
        # Note: This might use a different base URL path
        async with client:
            # First try with the same endpoint
            try:
                exec_result = await client.get_with_finder("ESSExecutionDetailsRF", requestId=request_id)
                print("General Execution Details:")
                print(json.dumps(exec_result, indent=2))
            except Exception as e:
                print(f"ESSExecutionDetailsRF not available on this endpoint: {e}")
                
    except Exception as e:
        print(f"Error getting general execution details: {e}")
    
    # 5. Analysis and recommendations
    print(f"\n5. ANALYSIS AND RECOMMENDATIONS:")
    print("-" * 40)
    
    if log_details or out_details:
        print("✅ Successfully retrieved execution details")
        
        # Analyze the log content if available
        if log_details and isinstance(log_details, dict):
            if "items" in log_details and log_details["items"]:
                item = log_details["items"][0]
                print(f"\nLog Details Analysis:")
                for key, value in item.items():
                    if value is not None and value != "":
                        print(f"  {key}: {value}")
        
        if out_details and isinstance(out_details, dict):
            if "items" in out_details and out_details["items"]:
                item = out_details["items"][0]
                print(f"\nOutput Details Analysis:")
                for key, value in item.items():
                    if value is not None and value != "":
                        print(f"  {key}: {value}")
    else:
        print("⚠️  Could not retrieve detailed execution logs")
        print("This might indicate:")
        print("- The job logs have been archived or purged")
        print("- Insufficient privileges to access execution details")
        print("- The job failed before generating detailed logs")
    
    print(f"\n6. NEXT STEPS:")
    print("-" * 40)
    print("1. Review the execution details above for specific error messages")
    print("2. Check Oracle ERP system logs for additional context")
    print("3. Verify input data format and content")
    print("4. Ensure proper user privileges for the job type")
    print("5. Contact Oracle administrator if logs are not accessible")


if __name__ == "__main__":
    # Analyze the failed request 6703843
    asyncio.run(get_comprehensive_failure_analysis(6703843))