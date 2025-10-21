#!/usr/bin/env python3
"""
Debug the ATAP job submission to see the full response
"""

import asyncio
import os
import sys

# Set environment variables
os.environ['ERP_BASE_URL'] = 'https://fa-ewul-dev3-saasfaprod1.fa.ocs.oraclecloud.com'
os.environ['ERP_USERNAME'] = 'ka6595@att.com'
os.environ['ERP_PASSWORD'] = 'Welcome2025$'

sys.path.append(os.path.dirname(__file__))
from erp_integration_mcp_server import _get_rest_client

async def debug_atap_submission():
    """Debug ATAP job submission with full response logging"""
    
    print("🔍 Debugging ATAP Job Submission")
    print("=" * 50)
    
    try:
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # ATAP job parameters
        request_payload = {
            "OperationName": "submitESSJobRequest",
            "JobPackageName": "/atap/br/validation/",
            "JobDefName": "ATAPMANUALINVBRVALJOB",
            "ESSParameters": "123"
        }
        
        print(f"📤 Request Payload:")
        for key, value in request_payload.items():
            print(f"  {key}: {value}")
        print()
        
        async with client:
            result = await client.post(request_payload)
        
        print(f"📥 Full Response:")
        print(f"Type: {type(result)}")
        print(f"Content: {result}")
        print()
        
        if isinstance(result, dict):
            print(f"📊 Response Analysis:")
            print(f"Keys: {list(result.keys())}")
            
            for key, value in result.items():
                print(f"  {key}: {value} (type: {type(value)})")
            
            # Check for request ID
            request_id = result.get("RequestId") or result.get("ReqstId")
            print(f"\n🎯 Request ID Found: {request_id}")
            
            # Check for error indicators
            if "Error" in result or "error" in result:
                print(f"❌ Error detected in response")
            
            # Check for status indicators
            if "Status" in result or "status" in result:
                status = result.get("Status") or result.get("status")
                print(f"📈 Status: {status}")
        
        return result
        
    except Exception as e:
        print(f"❌ Exception during submission: {e}")
        print(f"Exception type: {type(e).__name__}")
        
        # Try to get more details from the error
        if hasattr(e, 'response'):
            print(f"HTTP Status: {getattr(e.response, 'status_code', 'Unknown')}")
            if hasattr(e.response, 'text'):
                try:
                    error_text = e.response.text
                    print(f"Error Response: {error_text}")
                except:
                    pass
        
        return None

async def compare_with_working_job():
    """Compare with a job we know works"""
    
    print("\n" + "=" * 50)
    print("🔄 Comparing with Working Job")
    print("=" * 50)
    
    try:
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # Working job parameters
        request_payload = {
            "OperationName": "submitESSJobRequest",
            "JobPackageName": "oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader",
            "JobDefName": "InterfaceLoaderController",
            "ESSParameters": "1,10420,N,N"
        }
        
        print(f"📤 Working Job Request:")
        for key, value in request_payload.items():
            print(f"  {key}: {value}")
        print()
        
        async with client:
            result = await client.post(request_payload)
        
        print(f"📥 Working Job Response:")
        print(f"Type: {type(result)}")
        print(f"Content: {result}")
        
        return result
        
    except Exception as e:
        print(f"❌ Exception with working job: {e}")
        return None

async def main():
    """Run debug tests"""
    
    # Test 1: ATAP job with full debugging
    atap_result = await debug_atap_submission()
    
    # Test 2: Working job for comparison
    working_result = await compare_with_working_job()
    
    print("\n" + "=" * 50)
    print("📋 COMPARISON SUMMARY")
    print("=" * 50)
    
    if atap_result and working_result:
        print("Both jobs returned responses - comparing...")
        
        atap_req_id = atap_result.get("RequestId") or atap_result.get("ReqstId")
        working_req_id = working_result.get("RequestId") or working_result.get("ReqstId")
        
        print(f"ATAP Request ID: {atap_req_id}")
        print(f"Working Request ID: {working_req_id}")
        
        if atap_req_id == -1 and working_req_id > 0:
            print("❌ ATAP job is being rejected by the system")
            print("Possible reasons:")
            print("- Job package '/atap/br/validation/' doesn't exist")
            print("- Job definition 'ATAPMANUALINVBRVALJOB' doesn't exist")
            print("- User lacks permission for this job")
            print("- Job is disabled or misconfigured")

if __name__ == "__main__":
    asyncio.run(main())