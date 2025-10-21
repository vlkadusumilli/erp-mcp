#!/usr/bin/env python3
import asyncio
import os
import sys
import base64
import zipfile
import io

# Set environment variables
os.environ['ERP_BASE_URL'] = 'https://fa-ewul-dev3-saasfaprod1.fa.ocs.oraclecloud.com'
os.environ['ERP_USERNAME'] = 'ka6595@att.com'
os.environ['ERP_PASSWORD'] = 'Welcome2025$'

# Import the REST client
sys.path.append(os.path.dirname(__file__))
from erp_integration_mcp_server import _get_rest_client

async def get_error_details():
    try:
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        async with client:
            # Get log file
            log_result = await client.get_with_finder(
                "ESSJobExecutionDetailsRF", 
                requestId=6703843,
                fileType="log"
            )
            
            if log_result and "items" in log_result and log_result["items"]:
                item = log_result["items"][0]
                content = item.get("DocumentContent")
                
                if content:
                    # Decode base64 and extract ZIP
                    decoded_bytes = base64.b64decode(content)
                    
                    if decoded_bytes.startswith(b'PK'):
                        # It's a ZIP file
                        with zipfile.ZipFile(io.BytesIO(decoded_bytes), 'r') as zip_file:
                            file_list = zip_file.namelist()
                            print(f"Log ZIP contains: {file_list}")
                            
                            if file_list:
                                with zip_file.open(file_list[0]) as file:
                                    log_content = file.read().decode('utf-8', errors='ignore')
                                    print(f"\n=== LOG CONTENT ===")
                                    print(log_content)
                    else:
                        print("Log content (not ZIP):")
                        print(decoded_bytes.decode('utf-8', errors='ignore'))
                else:
                    print("No log content available")
            else:
                print("No log details found")
                
    except Exception as e:
        print(f"Error getting details: {e}")

if __name__ == "__main__":
    asyncio.run(get_error_details())