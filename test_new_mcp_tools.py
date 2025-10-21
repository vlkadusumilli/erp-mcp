#!/usr/bin/env python3
"""
Test the new MCP tools that were added to the ERP integration server:
1. download_ess_job_execution_details
2. get_document_for_document_id  
3. get_ess_execution_details
"""

import asyncio
import base64
import zipfile
import io
from mcp_erp_integration_download_ess_job_execution_details import download_ess_job_execution_details
from mcp_erp_integration_get_document_for_document_id import get_document_for_document_id
from mcp_erp_integration_get_ess_execution_details import get_ess_execution_details


def decode_and_extract_content(base64_content: str) -> str:
    """
    Decode base64 content and extract if it's a ZIP file.
    """
    if not base64_content:
        return "No content"
    
    try:
        # Decode base64
        decoded_bytes = base64.b64decode(base64_content)
        
        # Check if it's a ZIP file
        if decoded_bytes.startswith(b'PK'):
            # It's a ZIP file, extract the content
            with zipfile.ZipFile(io.BytesIO(decoded_bytes), 'r') as zip_file:
                file_list = zip_file.namelist()
                if file_list:
                    # Read the first file in the ZIP
                    with zip_file.open(file_list[0]) as file:
                        content = file.read().decode('utf-8', errors='ignore')
                        return f"ZIP file contains {len(file_list)} files. First file ({file_list[0]}):\n{content[:500]}..."
                else:
                    return "ZIP file is empty"
        else:
            # Try to decode as text
            return decoded_bytes.decode('utf-8', errors='ignore')[:500] + "..."
            
    except Exception as e:
        return f"Error decoding content: {e}"


async def test_download_ess_job_execution_details():
    """Test downloading ESS job execution details"""
    print("\n=== Testing download_ess_job_execution_details ===")
    
    # Test with log file
    print("Testing with log file...")
    result = await download_ess_job_execution_details(request_id=6703843, file_type="log")
    print(f"Success: {result.get('success')}")
    if result.get('success'):
        print(f"Request ID: {result.get('request_id')}")
        print(f"File Type: {result.get('file_type')}")
        print(f"Document ID: {result.get('document_id')}")
        print(f"Job Package: {result.get('job_package_name')}")
        print(f"Job Definition: {result.get('job_def_name')}")
        
        # Decode and show content
        content = result.get('document_content')
        if content:
            decoded_content = decode_and_extract_content(content)
            print(f"Content preview: {decoded_content[:200]}...")
    else:
        print(f"Error: {result.get('error')}")
    
    # Test with output file
    print("\nTesting with output file...")
    result = await download_ess_job_execution_details(request_id=6703843, file_type="out")
    print(f"Success: {result.get('success')}")
    if result.get('success'):
        content = result.get('document_content')
        if content:
            decoded_content = decode_and_extract_content(content)
            print(f"Output content preview: {decoded_content[:200]}...")


async def test_get_document_for_document_id():
    """Test getting document by document ID"""
    print("\n=== Testing get_document_for_document_id ===")
    
    result = await get_document_for_document_id(doc_id="4462")
    print(f"Success: {result.get('success')}")
    if result.get('success'):
        print(f"Document ID: {result.get('document_id')}")
        print(f"File Name: {result.get('file_name')}")
        print(f"Content Type: {result.get('content_type')}")
        print(f"Document Account: {result.get('document_account')}")
        
        # Decode and show content if available
        content = result.get('document_content')
        if content:
            decoded_content = decode_and_extract_content(content)
            print(f"Content preview: {decoded_content[:200]}...")
        else:
            print("No document content available")
    else:
        print(f"Error: {result.get('error')}")


async def test_get_ess_execution_details():
    """Test getting ESS execution details"""
    print("\n=== Testing get_ess_execution_details ===")
    
    result = await get_ess_execution_details(request_id=6703843)
    print(f"Success: {result.get('success')}")
    if result.get('success'):
        print(f"Request ID: {result.get('request_id')}")
        print(f"Job Package: {result.get('job_package_name')}")
        print(f"Job Definition: {result.get('job_def_name')}")
        print(f"Request Status: {result.get('request_status')}")
        
        # Show execution details
        execution_details = result.get('execution_details', {})
        print(f"Execution details keys: {list(execution_details.keys())}")
        
        # Show some key details
        for key in ["ProcessName", "StatusCode", "ParameterList"]:
            if key in execution_details:
                value = execution_details[key]
                if isinstance(value, str) and len(value) > 100:
                    print(f"{key}: {value[:100]}...")
                else:
                    print(f"{key}: {value}")
    else:
        print(f"Error: {result.get('error')}")


async def main():
    """Run all tests"""
    print("🚀 Testing New MCP Tools for ERP Integration")
    
    await test_download_ess_job_execution_details()
    await test_get_document_for_document_id()
    await test_get_ess_execution_details()
    
    print("\n🏁 All tests completed!")


if __name__ == "__main__":
    asyncio.run(main())