#!/usr/bin/env python3
"""
Oracle ERP Integration Service – MCP Server (Python) - KIRO COMPATIBLE VERSION
==============================================================================

This is a Kiro-compatible version of the MCP server that addresses the parameter validation issues.
The core functionality remains the same, but the tool definitions are modified for better compatibility.
"""

# Import everything from the original server
from erp_integration_mcp_server import *
import erp_integration_mcp_server as original

# Create a new FastMCP app for compatibility testing
compat_app = FastMCP("erp-integration-compat")


# Compatibility fix: Try different parameter patterns
@compat_app.tool()
async def get_ess_status_compat(request_id: int) -> dict:
    """
    Kiro-compatible version of get_ess_status.
    
    This version uses a simpler parameter structure that might be more compatible
    with Kiro's MCP client validation.
    """
    try:
        # Use the original function internally
        input_data = GetESSStatusInput(request_id=request_id)
        
        # Create a mock context
        class MockContext:
            pass
        
        ctx = MockContext()
        
        # Clear cache for fresh connection
        _get_rest_client.cache_clear()
        
        # Call the original enhanced function
        result = await original.get_ess_status(input_data, ctx)
        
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


@compat_app.tool()
async def ping_compat() -> str:
    """Kiro-compatible version of ping."""
    try:
        if not ERP_BASE_URL:
            return "pong (ERP not configured)"
        return f"pong ({ERP_BASE_URL})"
    except Exception as e:
        return f"pong (error: {e})"


@compat_app.tool()
async def upload_file_to_ucm_compat(
    file_path: str,
    content_type: str,
    document_account: str,
    document_title: str = None,
    document_author: str = None,
    file_name: str = None
) -> dict:
    """Kiro-compatible version of upload_file_to_ucm."""
    try:
        input_data = UploadToUCMInput(
            file_path=file_path,
            content_type=content_type,
            document_account=document_account,
            document_title=document_title,
            document_author=document_author,
            file_name=file_name
        )
        
        class MockContext:
            pass
        
        ctx = MockContext()
        _get_rest_client.cache_clear()
        
        result = await original.upload_file_to_ucm(input_data, ctx)
        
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


@compat_app.tool()
async def submit_ess_job_compat(
    job_package_name: str,
    job_definition_name: str,
    parameters: List[str] = None
) -> dict:
    """Kiro-compatible version of submit_ess_job."""
    try:
        input_data = SubmitESSJobInput(
            job_package_name=job_package_name,
            job_definition_name=job_definition_name,
            parameters=parameters or []
        )
        
        class MockContext:
            pass
        
        ctx = MockContext()
        _get_rest_client.cache_clear()
        
        result = await original.submit_ess_job(input_data, ctx)
        
        return {
            "request_id": result.request_id,
            "success": True
        }
        
    except Exception as e:
        return {
            "error": str(e),
            "success": False
        }


if __name__ == "__main__":
    print("Starting Kiro-compatible MCP server 'erp-integration-compat'…")
    print("This version uses simplified parameter structures for better Kiro compatibility.")
    if not (ERP_BASE_URL and ERP_USERNAME and ERP_PASSWORD):
        print("[WARN] ERP env not fully set. Set ERP_BASE_URL, ERP_USERNAME, ERP_PASSWORD before using tools.")
    compat_app.run()