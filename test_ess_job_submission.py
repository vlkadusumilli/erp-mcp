#!/usr/bin/env python3
"""
Test ESS job submission directly using Python without MCP
"""

import asyncio
import os
import sys
from dotenv import load_dotenv

# Set environment variables
os.environ['ERP_BASE_URL'] = 'https://fa-ewul-dev3-saasfaprod1.fa.ocs.oraclecloud.com'
os.environ['ERP_USERNAME'] = 'ka6595@att.com'
os.environ['ERP_PASSWORD'] = 'Welcome2025$'

# Import the REST client and functions
sys.path.append(os.path.dirname(__file__))
from erp_integration_mcp_server import _get_rest_client, submit_ess_job, SubmitESSJobInput


class MockContext:
    """Mock context to replace the Context parameter."""
    pass


async def test_ess_job_submission():
    """Test submitting the ATAP Manual Invoice BR Validation Job"""
    
    print("🚀 Testing ESS Job Submission")
    print("=" * 50)
    
    # Job details
    job_package_name = "/atap/br/validation/"
    job_definition_name = "ATAPMANUALINVBRVALJOB"
    parameters = ["123"]  # invoice_number = 123
    
    print(f"Job Package: {job_package_name}")
    print(f"Job Definition: {job_definition_name}")
    print(f"Parameters: {parameters}")
    print()
    
    try:
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        
        # Create input and mock context
        input_data = SubmitESSJobInput(
            job_package_name=job_package_name,
            job_definition_name=job_definition_name,
            parameters=parameters
        )
        ctx = MockContext()
        
        print("📤 Submitting ESS job...")
        
        # Call the original function
        result = await submit_ess_job(input_data, ctx)
        
        print("✅ Job submission completed!")
        print(f"Request ID: {result.request_id}")
        
        if result.request_id > 0:
            print("🎉 Job submitted successfully!")
            return result.request_id
        else:
            print("⚠️ Job submission returned invalid request ID")
            print("This could indicate:")
            print("- Job package/definition not found")
            print("- Parameter validation failed")
            print("- Permission issues")
            print("- Job configuration problems")
            return None
        
    except Exception as e:
        print(f"❌ Error submitting job: {e}")
        print(f"Error type: {type(e).__name__}")
        
        # Try to get more details from the error
        if hasattr(e, 'response'):
            print(f"HTTP Status: {e.response.status if hasattr(e.response, 'status') else 'Unknown'}")
            if hasattr(e.response, 'text'):
                try:
                    error_text = await e.response.text()
                    print(f"Error Response: {error_text[:500]}...")
                except:
                    pass
        
        return None


async def test_alternative_job():
    """Test with a more standard Oracle job to see if the issue is job-specific"""
    
    print("\n" + "=" * 50)
    print("🔄 Testing with Standard Oracle Job")
    print("=" * 50)
    
    # Try a standard Oracle interface loader job
    job_package_name = "oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader"
    job_definition_name = "FscmInterfaceLoader"
    parameters = []  # No parameters for basic test
    
    print(f"Job Package: {job_package_name}")
    print(f"Job Definition: {job_definition_name}")
    print(f"Parameters: {parameters}")
    print()
    
    try:
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        
        # Create input and mock context
        input_data = SubmitESSJobInput(
            job_package_name=job_package_name,
            job_definition_name=job_definition_name,
            parameters=parameters
        )
        ctx = MockContext()
        
        print("📤 Submitting standard Oracle ESS job...")
        
        # Call the original function
        result = await submit_ess_job(input_data, ctx)
        
        print("✅ Standard job submission completed!")
        print(f"Request ID: {result.request_id}")
        
        if result.request_id > 0:
            print("🎉 Standard job submitted successfully!")
            return result.request_id
        else:
            print("⚠️ Standard job also returned invalid request ID")
            return None
        
    except Exception as e:
        print(f"❌ Error submitting standard job: {e}")
        return None


async def main():
    """Run all tests"""
    
    # Test 1: ATAP job
    atap_request_id = await test_ess_job_submission()
    
    # Test 2: Standard Oracle job
    oracle_request_id = await test_alternative_job()
    
    print("\n" + "=" * 50)
    print("📊 SUMMARY")
    print("=" * 50)
    print(f"ATAP Job Request ID: {atap_request_id}")
    print(f"Oracle Job Request ID: {oracle_request_id}")
    
    if atap_request_id and atap_request_id > 0:
        print("✅ ATAP job submission successful")
    elif oracle_request_id and oracle_request_id > 0:
        print("⚠️ ATAP job failed, but Oracle job worked - likely job-specific issue")
    else:
        print("❌ Both jobs failed - likely system or permission issue")


if __name__ == "__main__":
    asyncio.run(main())