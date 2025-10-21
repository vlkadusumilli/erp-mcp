"""
Integration tests for Oracle ERP Integration MCP Server with real Oracle environment.

These tests use actual Oracle ERP credentials to verify the REST implementation
works correctly with the live Oracle Fusion environment.
"""
import asyncio
import os
import tempfile
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from erp_integration_mcp_server import (
    ERPRestClient,
    ERPError,
    ping,
    upload_file_to_ucm,
    submit_ess_job,
    get_ess_status,
    import_bulk_data,
    UploadToUCMInput,
    SubmitESSJobInput,
    GetESSStatusInput,
    ImportBulkDataInput,
    _get_rest_client
)
from mcp.server.fastmcp import Context


class MockContext:
    """Mock MCP context for testing."""
    pass


async def test_ping():
    """Test basic connectivity with ping tool."""
    print("Testing ping...")
    try:
        mock_ctx = MockContext()
        result = await ping({}, mock_ctx)
        print(f"✅ Ping successful: {result}")
        return True
    except Exception as e:
        print(f"❌ Ping failed: {e}")
        return False


async def test_rest_client_connection():
    """Test direct REST client connection."""
    print("Testing REST client connection...")
    try:
        client = _get_rest_client()
        print(f"✅ REST client created successfully")
        print(f"   Base URL: {client.base_url}")
        print(f"   Username: {client.username}")
        print(f"   Endpoint: {client.endpoint}")
        
        # Test a simple operation that should work (or fail gracefully)
        async with client:
            # Try to get ESS job status for a non-existent job (should return empty or error gracefully)
            try:
                result = await client.get_with_finder("ESSJobStatusRF", requestId=999999)
                print(f"✅ Finder query successful: {result}")
            except ERPError as e:
                if "Authentication failed" in str(e):
                    print(f"❌ Authentication failed: {e}")
                    return False
                else:
                    print(f"✅ Connection successful (expected error for non-existent job): {e}")
        
        return True
    except Exception as e:
        print(f"❌ REST client connection failed: {e}")
        return False


async def test_upload_small_file():
    """Test uploading a small CSV file to UCM."""
    print("Testing file upload to UCM...")
    try:
        # Clear the cache to get a fresh client
        _get_rest_client.cache_clear()
        
        # Create a small test CSV file
        test_content = "Name,Amount,Date\nTest User,100.50,2024-01-15\n"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
            f.write(test_content)
            temp_path = f.name
        
        try:
            mock_ctx = MockContext()
            input_data = UploadToUCMInput(
                file_path=temp_path,
                content_type="text/csv",
                document_account="fin$/receivables$/import$",
                document_title="Integration Test File",
                document_author="Integration Test"
            )
            
            result = await upload_file_to_ucm(input_data, mock_ctx)
            print(f"✅ File upload successful:")
            print(f"   Document ID: {result.document_id}")
            print(f"   File Name: {result.file_name}")
            return True, result.document_id
            
        finally:
            # Cleanup temp file
            if os.path.exists(temp_path):
                os.unlink(temp_path)
                
    except ERPError as e:
        if "Authentication failed" in str(e) or "Access forbidden" in str(e):
            print(f"❌ Upload failed - Authentication/Authorization: {e}")
        else:
            print(f"⚠️  Upload failed (may be expected): {e}")
        return False, None
    except Exception as e:
        print(f"❌ Upload failed with unexpected error: {e}")
        return False, None


async def test_submit_ess_job():
    """Test submitting a simple ESS job."""
    print("Testing ESS job submission...")
    try:
        # Clear the cache to get a fresh client
        _get_rest_client.cache_clear()
        
        mock_ctx = MockContext()
        
        # Try a simple ESS job - Load Interface File for Import
        input_data = SubmitESSJobInput(
            job_package_name="oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader",
            job_definition_name="InterfaceLoaderController",
            parameters=["1", "74883", "N", "N"]  # Basic parameters
        )
        
        result = await submit_ess_job(input_data, mock_ctx)
        print(f"✅ ESS job submission successful:")
        print(f"   Request ID: {result.request_id}")
        return True, result.request_id
        
    except ERPError as e:
        if "Authentication failed" in str(e) or "Access forbidden" in str(e):
            print(f"❌ ESS job submission failed - Authentication/Authorization: {e}")
        else:
            print(f"⚠️  ESS job submission failed (may be expected): {e}")
        return False, None
    except Exception as e:
        print(f"❌ ESS job submission failed with unexpected error: {e}")
        return False, None


async def test_get_ess_status(request_id):
    """Test getting ESS job status."""
    if not request_id:
        print("Skipping ESS status test - no request ID available")
        return False
        
    print(f"Testing ESS job status for request ID {request_id}...")
    try:
        # Clear the cache to get a fresh client
        _get_rest_client.cache_clear()
        
        mock_ctx = MockContext()
        input_data = GetESSStatusInput(request_id=request_id)
        
        result = await get_ess_status(input_data, mock_ctx)
        print(f"✅ ESS status check successful:")
        print(f"   Status: {result.status}")
        print(f"   Percent Complete: {result.percent_complete}")
        return True
        
    except ERPError as e:
        print(f"⚠️  ESS status check failed (may be expected): {e}")
        return False
    except Exception as e:
        print(f"❌ ESS status check failed with unexpected error: {e}")
        return False


async def test_import_bulk_data():
    """Test the new importBulkData operation."""
    print("Testing importBulkData operation...")
    try:
        # Clear the cache to get a fresh client
        _get_rest_client.cache_clear()
        
        # Create a small test CSV file
        test_content = "Name,Amount,Date\nBulk Test User,250.75,2024-01-16\n"
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
            f.write(test_content)
            temp_path = f.name
        
        try:
            mock_ctx = MockContext()
            input_data = ImportBulkDataInput(
                file_path=temp_path,
                content_type="text/csv",
                job_name="oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader,InterfaceLoaderController",
                parameters=["1", "74883", "N", "N"]
            )
            
            result = await import_bulk_data(input_data, mock_ctx)
            print(f"✅ ImportBulkData successful:")
            print(f"   Document ID: {result.document_id}")
            print(f"   File Name: {result.file_name}")
            print(f"   Request ID: {result.request_id}")
            return True, result.request_id
            
        finally:
            # Cleanup temp file
            if os.path.exists(temp_path):
                os.unlink(temp_path)
                
    except ERPError as e:
        if "Authentication failed" in str(e) or "Access forbidden" in str(e):
            print(f"❌ ImportBulkData failed - Authentication/Authorization: {e}")
        else:
            print(f"⚠️  ImportBulkData failed (may be expected): {e}")
        return False, None
    except Exception as e:
        print(f"❌ ImportBulkData failed with unexpected error: {e}")
        return False, None


async def main():
    """Run all integration tests."""
    print("=" * 60)
    print("Oracle ERP Integration - Integration Tests")
    print("=" * 60)
    print(f"Base URL: {os.getenv('ERP_BASE_URL')}")
    print(f"Username: {os.getenv('ERP_USERNAME')}")
    print("=" * 60)
    
    results = []
    
    # Test 1: Basic connectivity
    results.append(await test_ping())
    
    # Test 2: REST client connection
    results.append(await test_rest_client_connection())
    
    # Test 3: File upload
    upload_success, doc_id = await test_upload_small_file()
    results.append(upload_success)
    
    # Test 4: ESS job submission
    job_success, request_id = await test_submit_ess_job()
    results.append(job_success)
    
    # Test 5: ESS status check (if we have a request ID)
    if request_id:
        results.append(await test_get_ess_status(request_id))
    
    # Test 6: ImportBulkData operation
    bulk_success, bulk_request_id = await test_import_bulk_data()
    results.append(bulk_success)
    
    # Test 7: ESS status check for bulk operation (if we have a request ID)
    if bulk_request_id:
        results.append(await test_get_ess_status(bulk_request_id))
    
    # Summary
    print("=" * 60)
    print("Integration Test Summary")
    print("=" * 60)
    passed = sum(results)
    total = len(results)
    print(f"Tests Passed: {passed}/{total}")
    
    if passed == total:
        print("🎉 All integration tests passed!")
    elif passed > 0:
        print("⚠️  Some tests passed - partial functionality verified")
    else:
        print("❌ All tests failed - check credentials and network connectivity")
    
    return passed == total


if __name__ == "__main__":
    asyncio.run(main())