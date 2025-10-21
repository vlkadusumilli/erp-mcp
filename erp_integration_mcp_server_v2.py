#!/usr/bin/env python3
"""
Oracle ERP Integration Service – MCP Server (Python) - Version 2
================================================================

This version removes the Context parameter entirely to fix Kiro MCP validation issues.
All functionality is preserved but with simplified parameter structures.
"""

# Import all the core functionality from the original server
import sys
import os
sys.path.append(os.path.dirname(__file__))

from erp_integration_mcp_server import (
    # Import all the models and functions we need
    GetESSStatusInput, GetESSStatusResult, UploadToUCMInput, UploadToUCMResult,
    SubmitESSJobInput, SubmitESSJobResult, ImportBulkDataInput, ImportBulkDataResult,
    WaitForESSInput, _get_rest_client, ERP_BASE_URL, ERP_USERNAME, ERP_PASSWORD,
    ERPError, categorize_ess_status
)

from mcp.server.fastmcp import FastMCP
from typing import List, Optional
import asyncio
import os
import base64

# Create new MCP app without Context dependencies
app_v2 = FastMCP("erp-integration-v2")


class MockContext:
    """Mock context to replace the Context parameter."""
    pass


@app_v2.tool()
async def get_ess_status(request_id: int) -> dict:
    """
    Check the status of a submitted ESS job via REST API ESSJobStatusRF finder.
    
    Args:
        request_id: The ESS job request ID to check
        
    Returns:
        dict: Enhanced status information including:
        - status: The current job status (e.g., SUCCEEDED, ERROR, RUNNING, WAIT)
        - status_category: IN_PROGRESS, FINAL, OTHER, or UNKNOWN
        - is_terminal: True if job has reached a final state and won't change
        - requires_action: True if job requires user/admin intervention
        - percent_complete: Job completion percentage (if available)
    """
    try:
        from erp_integration_mcp_server import get_ess_status as original_get_ess_status
        
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        
        # Create input and mock context
        input_data = GetESSStatusInput(request_id=request_id)
        ctx = MockContext()
        
        # Call the original enhanced function
        result = await original_get_ess_status(input_data, ctx)
        
        # Return as dictionary for better compatibility
        return {
            "request_id": request_id,
            "status": result.status,
            "status_category": result.status_category,
            "is_terminal": result.is_terminal,
            "requires_action": result.requires_action,
            "percent_complete": result.percent_complete,
            "success": True
        }
        
    except Exception as e:
        return {
            "request_id": request_id,
            "error": str(e),
            "status": "ERROR",
            "success": False
        }


@app_v2.tool()
async def ping() -> str:
    """Health check: returns 'pong' with base URL."""
    try:
        if not ERP_BASE_URL:
            return "pong (ERP not configured)"
        return f"pong ({ERP_BASE_URL})"
    except Exception as e:
        return f"pong (error: {e})"


@app_v2.tool()
async def upload_file_to_ucm(
    file_path: str,
    content_type: str,
    document_account: str,
    document_title: Optional[str] = None,
    document_author: Optional[str] = None,
    file_name: Optional[str] = None,
    security_group: str = "FAFusionImportExport"
) -> dict:
    """
    Upload a file into Fusion UCM via REST API uploadFileToUCM operation.
    
    Args:
        file_path: Path on this host to the file to upload
        content_type: MIME type, e.g. text/csv or application/zip
        document_account: UCM Document Account, e.g. fin/receivables/import
        document_title: Optional title for the document in UCM
        document_author: Optional author of the document
        file_name: Optional override for the file name shown in UCM
        security_group: UCM Security Group (default: FAFusionImportExport)
        
    Returns:
        dict: Upload result with document_id and file_name
    """
    try:
        from erp_integration_mcp_server import upload_file_to_ucm as original_upload
        
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        
        # Create input and mock context
        input_data = UploadToUCMInput(
            file_path=file_path,
            content_type=content_type,
            document_account=document_account,
            document_title=document_title,
            document_author=document_author,
            file_name=file_name,
            security_group=security_group
        )
        ctx = MockContext()
        
        # Call the original function
        result = await original_upload(input_data, ctx)
        
        return {
            "document_id": result.document_id,
            "file_name": result.file_name,
            "success": True
        }
        
    except Exception as e:
        return {
            "error": str(e),
            "success": False
        }


@app_v2.tool()
async def submit_ess_job(
    job_package_name: str,
    job_definition_name: str,
    parameters: Optional[List[str]] = None
) -> dict:
    """
    Submit an ESS job via REST API submitESSJobRequest operation.
    
    Args:
        job_package_name: e.g. oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader
        job_definition_name: e.g. FscmInterfaceLoader or ImportAutoInvoice
        parameters: Ordered parameter list expected by the ESS job
        
    Returns:
        dict: Job submission result with request_id
    """
    try:
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # Convert parameter list to comma-separated string
        ess_parameters = ",".join(parameters) if parameters else ""
        
        # Create the request payload directly
        request_payload = {
            "OperationName": "submitESSJobRequest",
            "JobPackageName": job_package_name,
            "JobDefName": job_definition_name,
            "ESSParameters": ess_parameters
        }
        
        # Submit the job directly via REST API
        async with client:
            result = await client.post(request_payload)
        
        # Extract request ID from response
        if isinstance(result, dict):
            request_id = result.get("RequestId") or result.get("ReqstId")
            
            if request_id is not None:
                try:
                    request_id = int(request_id)
                    return {
                        "request_id": request_id,
                        "success": True
                    }
                except (ValueError, TypeError):
                    return {
                        "request_id": request_id,
                        "success": True,
                        "warning": f"Request ID is not numeric: {request_id}"
                    }
            else:
                return {
                    "error": f"No request ID in response: {result}",
                    "success": False,
                    "raw_response": result
                }
        else:
            return {
                "error": f"Unexpected response format: {result}",
                "success": False,
                "raw_response": result
            }
        
    except Exception as e:
        return {
            "error": str(e),
            "success": False
        }


@app_v2.tool()
async def import_bulk_data(
    file_path: str,
    content_type: str,
    job_name: str,
    parameters: Optional[List[str]] = None,
    file_name: Optional[str] = None
) -> dict:
    """
    Upload a file to UCM and submit an ESS job in a single operation.
    
    Args:
        file_path: Path on this host to the file to upload
        content_type: MIME type, e.g. text/csv or application/zip
        job_name: Combined job package and definition name (e.g., oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss)
        parameters: Ordered parameter list expected by the ESS job
        file_name: Optional override for the file name shown in UCM
        
    Returns:
        dict: Import result with document_id, file_name, and request_id
    """
    try:
        from erp_integration_mcp_server import import_bulk_data as original_import
        
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        
        # Create input and mock context
        input_data = ImportBulkDataInput(
            file_path=file_path,
            content_type=content_type,
            job_name=job_name,
            parameters=parameters or [],
            file_name=file_name
        )
        ctx = MockContext()
        
        # Call the original function
        result = await original_import(input_data, ctx)
        
        return {
            "document_id": result.document_id,
            "file_name": result.file_name,
            "request_id": result.request_id,
            "success": True
        }
        
    except Exception as e:
        return {
            "error": str(e),
            "success": False
        }


@app_v2.tool()
async def download_ess_job_execution_details(
    request_id: int,
    file_type: str = "log"
) -> dict:
    """
    Download ESS job execution details (logs/output) using ESSJobExecutionDetailsRF finder.
    
    Args:
        request_id: The ESS job request ID
        file_type: Type of file to retrieve ("log" or "out")
        
    Returns:
        dict: Execution details with base64-encoded content that can be decoded
    """
    try:
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # Use ESSJobExecutionDetailsRF finder
        async with client:
            result = await client.get_with_finder(
                "ESSJobExecutionDetailsRF", 
                requestId=request_id,
                fileType=file_type
            )
            
            # Process the result
            if isinstance(result, dict) and "items" in result and result["items"]:
                item = result["items"][0]
                
                # Extract key fields
                document_content = item.get("DocumentContent")
                document_id = item.get("DocumentId")
                file_name = item.get("FileName")
                content_type = item.get("ContentType")
                
                return {
                    "request_id": request_id,
                    "file_type": file_type,
                    "document_id": document_id,
                    "document_content": document_content,  # Base64 encoded
                    "file_name": file_name,
                    "content_type": content_type,
                    "job_package_name": item.get("JobPackageName"),
                    "job_def_name": item.get("JobDefName"),
                    "request_status": item.get("RequestStatus"),
                    "success": True
                }
            else:
                return {
                    "request_id": request_id,
                    "file_type": file_type,
                    "message": "No execution details found",
                    "success": False
                }
        
    except Exception as e:
        return {
            "request_id": request_id,
            "file_type": file_type,
            "error": str(e),
            "success": False
        }


@app_v2.tool()
async def get_document_for_document_id(
    doc_id: str
) -> dict:
    """
    Get document content by document ID using DocumentRF finder.
    
    Args:
        doc_id: The document ID to retrieve
        
    Returns:
        dict: Document information and content
    """
    try:
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # Use DocumentRF finder
        async with client:
            result = await client.get_with_finder(
                "DocumentRF", 
                docId=doc_id
            )
            
            # Process the result
            if isinstance(result, dict) and "items" in result and result["items"]:
                item = result["items"][0]
                
                return {
                    "doc_id": doc_id,
                    "document_id": item.get("DocumentId"),
                    "document_content": item.get("DocumentContent"),  # May be base64 encoded
                    "file_name": item.get("FileName"),
                    "content_type": item.get("ContentType"),
                    "document_account": item.get("DocumentAccount"),
                    "comments": item.get("Comments"),
                    "success": True
                }
            else:
                return {
                    "doc_id": doc_id,
                    "message": "No document found",
                    "success": False
                }
        
    except Exception as e:
        return {
            "doc_id": doc_id,
            "error": str(e),
            "success": False
        }


@app_v2.tool()
async def get_ess_execution_details(
    request_id: int
) -> dict:
    """
    Get ESS execution details using ESSExecutionDetailsRF finder.
    
    Args:
        request_id: The ESS job request ID
        
    Returns:
        dict: Detailed execution information for the ESS job
    """
    try:
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        client = _get_rest_client()
        
        # Use ESSExecutionDetailsRF finder
        async with client:
            result = await client.get_with_finder(
                "ESSExecutionDetailsRF", 
                requestId=request_id
            )
            
            # Process the result
            if isinstance(result, dict) and "items" in result and result["items"]:
                item = result["items"][0]
                
                # Extract all available execution details
                execution_details = {}
                for key, value in item.items():
                    if value is not None and value != "":
                        execution_details[key] = value
                
                return {
                    "request_id": request_id,
                    "execution_details": execution_details,
                    "job_package_name": item.get("JobPackageName"),
                    "job_def_name": item.get("JobDefName"),
                    "request_status": item.get("RequestStatus"),
                    "success": True
                }
            else:
                return {
                    "request_id": request_id,
                    "message": "No execution details found",
                    "success": False
                }
        
    except Exception as e:
        return {
            "request_id": request_id,
            "error": str(e),
            "success": False
        }


@app_v2.tool()
async def wait_for_ess_terminal(
    request_id: int,
    poll_seconds: int = 10,
    timeout_seconds: int = 3600
) -> dict:
    """
    Poll get_ess_status until the job reaches a terminal state or timeout.
    
    Args:
        request_id: ESS job request ID to monitor
        poll_seconds: Polling interval in seconds (2-120, default: 10)
        timeout_seconds: Maximum wait time in seconds (min: 30, default: 3600)
        
    Returns:
        dict: Final job status information
    """
    try:
        from erp_integration_mcp_server import wait_for_ess_terminal as original_wait
        
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        
        # Create input and mock context
        input_data = WaitForESSInput(
            request_id=request_id,
            poll_seconds=max(2, min(120, poll_seconds)),
            timeout_seconds=max(30, timeout_seconds)
        )
        ctx = MockContext()
        
        # Call the original function
        result = await original_wait(input_data, ctx)
        
        return {
            "request_id": request_id,
            "status": result.status,
            "status_category": result.status_category,
            "is_terminal": result.is_terminal,
            "requires_action": result.requires_action,
            "percent_complete": result.percent_complete,
            "success": True
        }
        
    except Exception as e:
        return {
            "request_id": request_id,
            "error": str(e),
            "success": False
        }


if __name__ == "__main__":
    print("Starting MCP server 'erp-integration-v2' (Kiro Compatible)…")
    print("This version removes Context parameters to fix Kiro MCP validation issues.")
    if not (ERP_BASE_URL and ERP_USERNAME and ERP_PASSWORD):
        print("[WARN] ERP env not fully set. Set ERP_BASE_URL, ERP_USERNAME, ERP_PASSWORD before using tools.")
    app_v2.run()