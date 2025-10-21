#!/usr/bin/env python3
"""
Test the fixed submit_ess_job implementation
"""

import asyncio
import os
import sys

# Set environment variables
os.environ['ERP_BASE_URL'] = 'https://fa-ewul-dev3-saasfaprod1.fa.ocs.oraclecloud.com'
os.environ['ERP_USERNAME'] = 'ka6595@att.com'
os.environ['ERP_PASSWORD'] = 'Welcome2025$'

sys.path.append(os.path.dirname(__file__))
from erp_integration_mcp_server_v2 import submit_ess_job

async def test_fixed_submit():
    """Test the fixed submit_ess_job function"""
    
    print("🔧 Testing Fixed ESS Job Submission")
    print("=" * 50)
    
    # Test with the working job parameters
    job_package_name = "oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader"
    job_definition_name = "InterfaceLoaderController"
    parameters = ["1", "10420", "N", "N"]
    
    print(f"Job Package: {job_package_name}")
    print(f"Job Definition: {job_definition_name}")
    print(f"Parameters: {parameters}")
    print()
    
    try:
        result = await submit_ess_job(
            job_package_name=job_package_name,
            job_definition_name=job_definition_name,
            parameters=parameters
        )
        
        print("📊 RESULT:")
        print(f"Success: {result.get('success')}")
        print(f"Request ID: {result.get('request_id')}")
        
        if result.get('error'):
            print(f"Error: {result.get('error')}")
        
        if result.get('warning'):
            print(f"Warning: {result.get('warning')}")
            
        if result.get('raw_response'):
            print(f"Raw Response: {result.get('raw_response')}")
        
        return result
        
    except Exception as e:
        print(f"❌ Exception: {e}")
        return None

if __name__ == "__main__":
    asyncio.run(test_fixed_submit())