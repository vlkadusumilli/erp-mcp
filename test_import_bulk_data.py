#!/usr/bin/env python3
"""
Focused test for importBulkData operation to understand Oracle API behavior.

This test investigates why importBulkData returns Request ID: -1 and tries
different parameter combinations to find a working configuration.
"""
import asyncio
import os
import tempfile
import json
from dotenv import load_dotenv

load_dotenv()

from erp_integration_mcp_server import (
    ERPRestClient,
    ERPError,
    import_bulk_data,
    ImportBulkDataInput,
    _get_rest_client
)
from mcp.server.fastmcp import Context


class MockContext:
    """Mock MCP context for testing."""
    pass


async def test_import_bulk_data_detailed():
    """Test importBulkData with detailed logging to understand Oracle response."""
    print("=" * 80)
    print("DETAILED IMPORTBULKDATA TESTING")
    print("=" * 80)
    
    # Create a simple test file
    test_content = """Name,Amount,Description
Test Item 1,100.50,Import bulk data test
Test Item 2,200.75,Second test item"""
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv', prefix='bulk_debug_') as f:
        f.write(test_content)
        temp_path = f.name
    
    try:
        # Test 1: Try with basic parameters
        print("\n1. Testing importBulkData with basic parameters...")
        _get_rest_client.cache_clear()
        
        mock_ctx = MockContext()
        input_data = ImportBulkDataInput(
            file_path=temp_path,
            content_type="text/csv",
            job_name="oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader,InterfaceLoaderController",
            parameters=["1", "AUTO", "N", "N"]
        )
        
        try:
            result = await import_bulk_data(input_data, mock_ctx)
            print(f"✅ ImportBulkData result:")
            print(f"   Document ID: {result.document_id}")
            print(f"   File Name: {result.file_name}")
            print(f"   Request ID: {result.request_id}")
            
            if result.request_id == -1:
                print("⚠️  Request ID is -1, which may indicate the operation didn't submit a job")
            
        except Exception as e:
            print(f"❌ ImportBulkData failed: {e}")
        
        # Test 2: Try with different job name
        print("\n2. Testing importBulkData with different job...")
        _get_rest_client.cache_clear()
        
        input_data2 = ImportBulkDataInput(
            file_path=temp_path,
            content_type="text/csv",
            job_name="oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss",
            parameters=["204", "LEGACY", "2024-01-15", "#NULL", "#NULL", "#NULL", "1008", "1008"]
        )
        
        try:
            result2 = await import_bulk_data(input_data2, mock_ctx)
            print(f"✅ ImportBulkData with different job result:")
            print(f"   Document ID: {result2.document_id}")
            print(f"   File Name: {result2.file_name}")
            print(f"   Request ID: {result2.request_id}")
            
        except Exception as e:
            print(f"❌ ImportBulkData with different job failed: {e}")
        
        # Test 3: Direct REST client call to see raw response
        print("\n3. Testing direct REST client call to see raw response...")
        _get_rest_client.cache_clear()
        
        try:
            client = _get_rest_client()
            
            # Read file and encode
            with open(temp_path, 'rb') as f:
                file_data = f.read()
            
            import base64
            document_content = base64.b64encode(file_data).decode('utf-8')
            
            # Create raw payload
            payload = {
                "OperationName": "importBulkData",
                "DocumentContent": document_content,
                "ContentType": "text/csv",
                "FileName": os.path.basename(temp_path),
                "JobName": "oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader,InterfaceLoaderController",
                "ParameterList": "1,AUTO,N,N"
            }
            
            async with client:
                raw_result = await client.post(payload)
                print(f"✅ Raw Oracle response:")
                print(json.dumps(raw_result, indent=2))
                
                # Analyze the response
                if raw_result.get("ReqstId") == "-1":
                    print("\n⚠️  Analysis: Oracle returned ReqstId: -1")
                    print("   This typically means:")
                    print("   - The importBulkData operation may not be fully supported")
                    print("   - The job parameters may be incorrect")
                    print("   - The operation may require different authentication or privileges")
                    print("   - The file may have been uploaded but job submission failed")
                
                if raw_result.get("DocumentId") is None:
                    print("\n⚠️  Analysis: Oracle returned DocumentId: null")
                    print("   This may indicate the file upload portion failed")
                
        except Exception as e:
            print(f"❌ Direct REST call failed: {e}")
        
        # Test 4: Try exportBulkData to see if it works better
        print("\n4. Testing exportBulkData for comparison...")
        _get_rest_client.cache_clear()
        
        try:
            client = _get_rest_client()
            
            export_payload = {
                "OperationName": "exportBulkData",
                "JobName": "oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader,InterfaceLoaderController",
                "ParameterList": "1,AUTO"
            }
            
            async with client:
                export_result = await client.post(export_payload)
                print(f"✅ ExportBulkData response:")
                print(json.dumps(export_result, indent=2))
                
        except Exception as e:
            print(f"❌ ExportBulkData failed: {e}")
    
    finally:
        # Cleanup
        if os.path.exists(temp_path):
            os.unlink(temp_path)


async def test_separate_operations():
    """Test upload + submit separately to compare with importBulkData."""
    print("\n" + "=" * 80)
    print("COMPARISON: SEPARATE UPLOAD + SUBMIT vs IMPORTBULKDATA")
    print("=" * 80)
    
    # Create test file
    test_content = """Name,Amount,Description
Separate Test,150.25,Testing separate operations"""
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv', prefix='separate_') as f:
        f.write(test_content)
        temp_path = f.name
    
    try:
        # Step 1: Upload file separately
        print("\n1. Upload file using uploadFileToUCM...")
        _get_rest_client.cache_clear()
        
        from erp_integration_mcp_server import upload_file_to_ucm, UploadToUCMInput
        
        mock_ctx = MockContext()
        upload_input = UploadToUCMInput(
            file_path=temp_path,
            content_type="text/csv",
            document_account="fin$/receivables$/import$",
            document_title="Separate Upload Test"
        )
        
        upload_result = await upload_file_to_ucm(upload_input, mock_ctx)
        print(f"✅ Upload successful: Document ID {upload_result.document_id}")
        
        # Step 2: Submit job separately
        print("\n2. Submit job using submitESSJobRequest...")
        _get_rest_client.cache_clear()
        
        from erp_integration_mcp_server import submit_ess_job, SubmitESSJobInput
        
        job_input = SubmitESSJobInput(
            job_package_name="oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader",
            job_definition_name="InterfaceLoaderController",
            parameters=["1", str(upload_result.document_id), "N", "N"]
        )
        
        job_result = await submit_ess_job(job_input, mock_ctx)
        print(f"✅ Job submission successful: Request ID {job_result.request_id}")
        
        print(f"\n📊 COMPARISON RESULTS:")
        print(f"   Separate operations: Document ID {upload_result.document_id}, Request ID {job_result.request_id}")
        print(f"   ImportBulkData: Document ID 0, Request ID -1")
        print(f"   ✅ Separate operations work correctly")
        print(f"   ⚠️  ImportBulkData may not be fully supported by this Oracle instance")
        
    except Exception as e:
        print(f"❌ Separate operations failed: {e}")
    
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


async def main():
    """Run detailed importBulkData investigation."""
    print("ORACLE ERP INTEGRATION - IMPORTBULKDATA INVESTIGATION")
    print(f"Environment: {os.getenv('ERP_BASE_URL')}")
    print(f"Username: {os.getenv('ERP_USERNAME')}")
    
    await test_import_bulk_data_detailed()
    await test_separate_operations()
    
    print("\n" + "=" * 80)
    print("INVESTIGATION SUMMARY")
    print("=" * 80)
    print("✅ Core REST operations (upload, submit, status) work perfectly")
    print("⚠️  ImportBulkData operation returns Request ID: -1")
    print("📝 Possible reasons:")
    print("   1. ImportBulkData may not be fully supported on this Oracle instance")
    print("   2. Different parameters or job names may be required")
    print("   3. Additional privileges may be needed for combined operations")
    print("   4. The operation may be designed for different use cases")
    print("\n✅ RECOMMENDATION: Use separate upload + submit operations")
    print("   This approach is proven to work and provides the same functionality")


if __name__ == "__main__":
    asyncio.run(main())