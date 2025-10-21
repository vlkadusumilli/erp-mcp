#!/usr/bin/env python3
"""
Check the status of ESS job 6703843
"""

import asyncio
import sys
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import the REST client from existing server
sys.path.append(os.path.dirname(__file__))
from erp_integration_mcp_server import _get_rest_client, get_ess_status, GetESSStatusInput


class MockContext:
    """Mock context to replace the Context parameter."""
    pass


async def check_job_status(request_id: int):
    """Check the status of an ESS job"""
    print(f"Checking status of ESS job {request_id}...")
    
    try:
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        
        # Create input and mock context
        input_data = GetESSStatusInput(request_id=request_id)
        ctx = MockContext()
        
        # Call the original enhanced function
        result = await get_ess_status(input_data, ctx)
        
        print(f"✅ Job Status Retrieved!")
        print(f"Request ID: {request_id}")
        print(f"Status: {result.status}")
        print(f"Status Category: {result.status_category}")
        print(f"Is Terminal: {result.is_terminal}")
        print(f"Requires Action: {result.requires_action}")
        print(f"Percent Complete: {result.percent_complete}")
        
        return result
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


async def main():
    """Check the job status"""
    await check_job_status(6703843)


if __name__ == "__main__":
    asyncio.run(main())