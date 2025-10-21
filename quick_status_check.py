#!/usr/bin/env python3
import asyncio
import os
import sys
from dotenv import load_dotenv

# Set environment variables
os.environ['ERP_BASE_URL'] = 'https://fa-ewul-dev3-saasfaprod1.fa.ocs.oraclecloud.com'
os.environ['ERP_USERNAME'] = 'ka6595@att.com'
os.environ['ERP_PASSWORD'] = 'Welcome2025$'

# Import the REST client
sys.path.append(os.path.dirname(__file__))
from erp_integration_mcp_server import _get_rest_client

async def check_status():
    try:
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        async with client:
            result = await client.get_with_finder("ESSJobStatusRF", requestId=6703843)
            
            if result and "items" in result and result["items"]:
                item = result["items"][0]
                print(f"Job 6703843 Status: {item.get('RequestStatus', 'Unknown')}")
                print(f"Status Code: {item.get('StatusCode', 'Unknown')}")
                print(f"Process Name: {item.get('ProcessName', 'Unknown')}")
                return item
            else:
                print("No status found for job 6703843")
                return None
                
    except Exception as e:
        print(f"Error: {e}")
        return None

if __name__ == "__main__":
    asyncio.run(check_status())