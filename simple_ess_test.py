#!/usr/bin/env python3
"""
Simple ESS job submission test
Run this manually to test the ATAP job submission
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

async def test_direct_submission():
    """Test direct REST API call for ESS job submission"""
    
    try:
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # Job submission payload
        job_data = {
            "JobPackageName": "/atap/br/validation/",
            "JobDefName": "ATAPMANUALINVBRVALJOB",
            "ESSParameters": "123"  # invoice_number parameter
        }
        
        print(f"Submitting job: {job_data}")
        
        async with client:
            # Direct REST API call to submit ESS job
            result = await client.post_json("submitESSJobRequest", job_data)
            
            print(f"Result: {result}")
            
            if isinstance(result, dict) and "RequestId" in result:
                request_id = result["RequestId"]
                print(f"✅ Job submitted! Request ID: {request_id}")
                return request_id
            else:
                print(f"⚠️ Unexpected response: {result}")
                return None
                
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

if __name__ == "__main__":
    asyncio.run(test_direct_submission())