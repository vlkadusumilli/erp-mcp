#!/usr/bin/env python3
"""
Test script for new ERP integration endpoints:
1. downloadESSJobExecutionDetails (ESSJobExecutionDetailsRF)
2. getDocumentForDocumentId (DocumentRF) 
3. getESSExecutionDetails (ESSExecutionDetailsRF)
"""

import asyncio
import os
import sys
import base64
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import the REST client from existing server
sys.path.append(os.path.dirname(__file__))
from erp_integration_mcp_server import _get_rest_client, ERP_BASE_URL, ERP_USERNAME, ERP_PASSWORD


async def test_ess_job_execution_details(request_id: int, file_type: str = "log"):
    """
    Test ESSJobExecutionDetailsRF finder
    Sample: https://<host><port>/fscmRestApi/resources/11.13.18.05/erpintegrations?finder=ESSJobExecutionDetailsRF;requestId=1143449,fileType=log
    """
    print(f"\n=== Testing ESSJobExecutionDetailsRF ===")
    print(f"Request ID: {request_id}, File Type: {file_type}")
    
    try:
        # Clear cache and get fresh client
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        async with client:
            result = await client.get_with_finder(
                "ESSJobExecutionDetailsRF", 
                requestId=request_id,
                fileType=file_type
            )
            
            print(f"✅ Success! Response type: {type(result)}")
            if isinstance(result, dict):
                print(f"Keys: {list(result.keys())}")
                if "items" in result:
                    print(f"Items count: {len(result['items'])}")
                    if result["items"]:
                        item = result["items"][0]
                        print(f"First item keys: {list(item.keys())}")
                        # Print some key fields if they exist
                        for key in ["ReqstId", "FileType", "DocumentContent", "FileName", "ContentType"]:
                            if key in item:
                                value = item[key]
                                if key == "DocumentContent" and value:
                                    # Decode base64 content
                                    try:
                                        decoded_bytes = base64.b64decode(value)
                                        # Check if it's a ZIP file (starts with PK)
                                        if decoded_bytes.startswith(b'PK'):
                                            print(f"{key} (ZIP file): {len(decoded_bytes)} bytes")
                                        else:
                                            # Try to decode as text
                                            decoded_content = decoded_bytes.decode('utf-8')
                                            print(f"{key} (decoded): {decoded_content[:200]}...")
                                    except Exception as decode_error:
                                        print(f"{key} (base64): {value[:100]}... (decode error: {decode_error})")
                                elif isinstance(value, str) and len(value) > 100:
                                    print(f"{key}: {value[:100]}...")
                                else:
                                    print(f"{key}: {value}")
            
            return result
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


async def test_document_rf(doc_id: str):
    """
    Test DocumentRF finder
    Sample: https://<host><port>/fscmRestApi/resources/11.13.18.05/erpintegrations?finder=DocumentRF;docId=4462
    """
    print(f"\n=== Testing DocumentRF ===")
    print(f"Document ID: {doc_id}")
    
    try:
        # Clear cache and get fresh client
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        async with client:
            result = await client.get_with_finder(
                "DocumentRF", 
                docId=doc_id
            )
            
            print(f"✅ Success! Response type: {type(result)}")
            if isinstance(result, dict):
                print(f"Keys: {list(result.keys())}")
                if "items" in result:
                    print(f"Items count: {len(result['items'])}")
                    if result["items"]:
                        item = result["items"][0]
                        print(f"First item keys: {list(item.keys())}")
                        # Print some key fields if they exist
                        for key in ["DocumentId", "DocumentTitle", "DocumentContent", "ContentType", "FileName"]:
                            if key in item:
                                value = item[key]
                                if key == "DocumentContent" and value:
                                    # Decode base64 content
                                    try:
                                        decoded_bytes = base64.b64decode(value)
                                        # Check if it's a ZIP file (starts with PK)
                                        if decoded_bytes.startswith(b'PK'):
                                            print(f"{key} (ZIP file): {len(decoded_bytes)} bytes")
                                        else:
                                            # Try to decode as text
                                            decoded_content = decoded_bytes.decode('utf-8')
                                            print(f"{key} (decoded): {decoded_content[:200]}...")
                                    except Exception as decode_error:
                                        print(f"{key} (base64): {value[:100]}... (decode error: {decode_error})")
                                elif isinstance(value, str) and len(value) > 100:
                                    print(f"{key}: {value[:100]}...")
                                else:
                                    print(f"{key}: {value}")
            
            return result
            
    except Exception as e:
        print(f"❌ Error: {e}")
        return None


async def test_ess_execution_details_rf(request_id: int):
    """
    Test ESSExecutionDetailsRF finder (different from ESSJobExecutionDetailsRF)
    Sample: https://<host><port>/financialCommonApi/resources/11.1.13/erpintegrations?finder=ESSExecutionDetailsRF;requestId=8313
    Note: This uses financialCommonApi instead of fscmRestApi
    """
    print(f"\n=== Testing ESSExecutionDetailsRF ===")
    print(f"Request ID: {request_id}")
    
    try:
        # Clear cache and get fresh client
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # This endpoint uses a different base path - financialCommonApi instead of fscmRestApi
        # We need to modify the client or create a new one for this specific endpoint
        
        # For now, let's try with the regular client and see what happens
        async with client:
            result = await client.get_with_finder(
                "ESSExecutionDetailsRF", 
                requestId=request_id
            )
            
            print(f"✅ Success! Response type: {type(result)}")
            if isinstance(result, dict):
                print(f"Keys: {list(result.keys())}")
                if "items" in result:
                    print(f"Items count: {len(result['items'])}")
                    if result["items"]:
                        item = result["items"][0]
                        print(f"First item keys: {list(item.keys())}")
                        # Print some key fields if they exist
                        for key in ["RequestId", "ExecutionDetails", "Status", "ErrorMessage"]:
                            if key in item:
                                value = item[key]
                                if isinstance(value, str) and len(value) > 100:
                                    print(f"{key}: {value[:100]}...")
                                else:
                                    print(f"{key}: {value}")
            
            return result
            
    except Exception as e:
        print(f"❌ Error: {e}")
        print("Note: This endpoint might require financialCommonApi base URL instead of fscmRestApi")
        return None


async def main():
    """Test all new endpoints with sample data"""
    
    print("🚀 Testing New ERP Integration Endpoints")
    print(f"Base URL: {ERP_BASE_URL}")
    print(f"Username: {ERP_USERNAME}")
    
    if not all([ERP_BASE_URL, ERP_USERNAME, ERP_PASSWORD]):
        print("❌ Missing ERP configuration. Please set ERP_BASE_URL, ERP_USERNAME, ERP_PASSWORD")
        return
    
    # Test with sample request IDs - you may need to adjust these based on your system
    test_request_id = 6703843  # Updated request ID
    test_doc_id = "4462"       # From the sample URL
    
    # Test 1: ESSJobExecutionDetailsRF with log file
    await test_ess_job_execution_details(test_request_id, "log")
    
    # Test 2: ESSJobExecutionDetailsRF with out file
    await test_ess_job_execution_details(test_request_id, "out")
    
    # Test 3: DocumentRF
    await test_document_rf(test_doc_id)
    
    # Test 4: ESSExecutionDetailsRF
    await test_ess_execution_details_rf(test_request_id)
    
    print("\n🏁 Testing complete!")


if __name__ == "__main__":
    asyncio.run(main())