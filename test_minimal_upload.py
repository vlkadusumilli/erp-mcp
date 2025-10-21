"""
Test with absolutely minimal fields to see what Oracle API accepts.
"""
import asyncio
import base64
import os
import tempfile
from dotenv import load_dotenv

load_dotenv()

from erp_integration_mcp_server import _get_rest_client


async def test_minimal_upload():
    """Test with only the most basic fields."""
    print("Testing minimal upload with basic fields only...")
    
    # Clear cache for fresh client
    _get_rest_client.cache_clear()
    client = _get_rest_client()
    
    # Create a small test CSV file
    test_content = "Name,Amount\nTest User,100.50\n"
    
    # Convert to Base64
    document_content = base64.b64encode(test_content.encode('utf-8')).decode('utf-8')
    
    # Try with minimal payload - just the operation and required fields
    minimal_payload = {
        "OperationName": "uploadFileToUCM",
        "DocumentContent": document_content,
        "ContentType": "text/csv",
        "FileName": "test.csv",
        "DocumentAccount": "fin$/receivables$/import$"
    }
    
    try:
        async with client:
            result = await client.post(minimal_payload)
            print(f"✅ Minimal upload successful: {result}")
            return True
    except Exception as e:
        print(f"❌ Minimal upload failed: {e}")
        
        # Try even more minimal - without DocumentAccount
        print("Trying without DocumentAccount...")
        try:
            minimal_payload2 = {
                "OperationName": "uploadFileToUCM",
                "DocumentContent": document_content,
                "ContentType": "text/csv",
                "FileName": "test.csv"
            }
            
            async with client:
                result = await client.post(minimal_payload2)
                print(f"✅ Ultra-minimal upload successful: {result}")
                return True
        except Exception as e2:
            print(f"❌ Ultra-minimal upload also failed: {e2}")
            return False


if __name__ == "__main__":
    asyncio.run(test_minimal_upload())