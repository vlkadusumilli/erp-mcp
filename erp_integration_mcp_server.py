"""
Oracle ERP Integration Service – MCP Server (Python)
====================================================

This MCP server exposes safe, high‑level tools for Oracle Fusion ERP Cloud's
**REST API** so your AI clients can:

1) Upload files to UCM (for later imports) via uploadFileToUCM REST operation
2) Submit ESS jobs (e.g., Load Interface File, Import processes) via submitESSJobRequest REST operation
3) Check ESS job status via ESSJobStatusRF REST finder
4) Import bulk data (combined file upload and job submission) via importBulkData REST operation

It uses HTTP Basic Authentication over TLS and connects to Oracle's REST API endpoint:
  {base_url}/fscmRestApi/resources/11.13.18.05/erpintegrations

Designed to run against Oracle Fusion instances like:
  https://fa-ewul-dev3-saasfaprod1.fa.ocs.oraclecloud.com/

-------------------------
Quick start
-------------------------
1) Python 3.10+
2) Install deps:
   pip install "mcp[server]>=1.1.0" httpx>=0.24.0 pydantic==2.* python-dotenv

3) Set env (e.g. in a .env file next to this script):
   ERP_BASE_URL=https://fa-ewul-dev3-saasfaprod1.fa.ocs.oraclecloud.com
   ERP_USERNAME=your.integration.user@yourdomain.com
   ERP_PASSWORD=your-strong-password
   # Optional: set to "false" to skip TLS verification (not recommended)
   ERP_VERIFY_SSL=true

4) Run:
   python erp_integration_mcp_server.py

5) Example MCP client config (Claude Desktop / OpenRouter clients use similar):
   {
     "mcpServers": {
       "erp-integration": {
         "command": "python",
         "args": ["/absolute/path/erp_integration_mcp_server.py"],
         "env": {
           "ERP_BASE_URL": "https://fa-ewul-dev3-saasfaprod1.fa.ocs.oraclecloud.com",
           "ERP_USERNAME": "your.integration.user@yourdomain.com",
           "ERP_PASSWORD": "***"
         }
       }
     }
   }

Notes
-----
• Your Fusion user must have privileges to call REST API endpoints (/fscmRestApi/resources/*/erpintegrations) and submit ESS jobs.
• For production, keep VERIFY_SSL=true and use an integration user with least‑privilege roles.
• Parameter shapes for ESS jobs vary by program; pass the exact ordered list that the job expects.
• REST API uses JSON payloads with Base64-encoded file content and comma-separated parameter lists.

importBulkData Usage Examples
-----------------------------
The importBulkData operation combines file upload and ESS job submission in a single atomic operation.
This is more efficient than separate upload_file_to_ucm and submit_ess_job calls.

Example 1: Import Auto Invoice data
{
  "file_path": "/path/to/invoice_data.csv",
  "content_type": "text/csv",
  "job_name": "oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss",
  "parameters": ["204", "LEGACY", "2020-04-25", "#NULL", "#NULL", "#NULL", "1008", "1008"]
}

Example 2: Import GL Journal data
{
  "file_path": "/path/to/journal_data.zip",
  "content_type": "application/zip", 
  "job_name": "oracle/apps/ess/financials/generalLedger/programs/common,JournalImportLauncher",
  "parameters": ["NEW", "N", "N", "204"]
}

Example 3: Import Supplier data
{
  "file_path": "/path/to/supplier_data.csv",
  "content_type": "text/csv",
  "job_name": "oracle/apps/ess/financials/payables/suppliers/programs,SupplierImportProgram", 
  "parameters": ["MERGE", "204"]
}

The operation returns both document_id (UCM) and request_id (ESS job) for monitoring progress.

"""
from __future__ import annotations

import asyncio
import base64
import os
from functools import lru_cache
from typing import Any, List, Optional

from mcp.server.fastmcp import FastMCP, Context
from pydantic import BaseModel, Field
from dotenv import load_dotenv

# HTTP client for REST API
import httpx

# ---------------------
# Env / configuration
# ---------------------
load_dotenv()

ERP_BASE_URL = os.getenv("ERP_BASE_URL", "").rstrip("/")
ERP_USERNAME = os.getenv("ERP_USERNAME", "")
ERP_PASSWORD = os.getenv("ERP_PASSWORD", "")
VERIFY_SSL = os.getenv("ERP_VERIFY_SSL", "true").lower() not in {"false", "0", "no"}

REST_ENDPOINT = f"{ERP_BASE_URL}/fscmRestApi/resources/11.13.18.05/erpintegrations" if ERP_BASE_URL else ""

if not (ERP_BASE_URL and ERP_USERNAME and ERP_PASSWORD):
    # We deliberately don't crash at import time; the tools will surface clear errors.
    pass

# ---------------------
# Helpers
# ---------------------
class ERPError(RuntimeError):
    pass

class ERPRestClient:
    """REST client for Oracle ERP Integration Service."""
    
    def __init__(self, base_url: str, username: str, password: str, verify_ssl: bool = True):
        """Initialize the REST client with authentication and configuration.
        
        Args:
            base_url: Base URL for Oracle Fusion instance
            username: Integration user username
            password: Integration user password
            verify_ssl: Whether to verify SSL certificates
            
        Raises:
            ERPError: If configuration parameters are invalid
        """
        # Validate required parameters
        if not base_url or not base_url.strip():
            raise ERPError("base_url cannot be empty")
        if not username or not username.strip():
            raise ERPError("username cannot be empty")
        if not password or not password.strip():
            raise ERPError("password cannot be empty")
        
        self.base_url = base_url.rstrip("/")
        self.username = username.strip()
        self.password = password
        self.verify_ssl = verify_ssl
        
        # Validate base URL format
        if not self.base_url.startswith(("http://", "https://")):
            raise ERPError(f"Invalid base_url format: {base_url}. Must start with http:// or https://")
        
        # REST API endpoint
        self.endpoint = f"{self.base_url}/fscmRestApi/resources/11.13.18.05/erpintegrations"
        
        # HTTP Basic Auth tuple
        self.auth = (self.username, self.password)
        
        try:
            # Create async HTTP client with connection pooling and timeout
            self.session = httpx.AsyncClient(
                auth=self.auth,
                verify=verify_ssl,
                timeout=httpx.Timeout(120.0),
                limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
            )
        except Exception as e:
            raise ERPError(f"Failed to initialize HTTP client: {str(e)}") from e
    
    async def close(self):
        """Close the HTTP client session."""
        await self.session.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()
    
    async def post(self, payload: dict) -> dict:
        """Execute a POST operation to the ERP integrations endpoint.
        
        Args:
            payload: JSON payload containing the operation and parameters
            
        Returns:
            dict: Parsed JSON response from the API
            
        Raises:
            ERPError: For HTTP errors or invalid responses
        """
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        try:
            response = await self.session.post(
                self.endpoint,
                json=payload,
                headers=headers
            )
            
            # Handle HTTP error status codes with Oracle-specific messages
            if response.status_code == 401:
                raise ERPError("Authentication failed. Check ERP_USERNAME and ERP_PASSWORD. Ensure the user has ErpIntegrationService privileges.")
            elif response.status_code == 403:
                raise ERPError("Access forbidden. The user may lack required privileges for ErpIntegrationService operations.")
            elif response.status_code == 404:
                raise ERPError("ERP endpoint not found. Check ERP_BASE_URL configuration and ensure the REST API version is supported.")
            elif response.status_code == 500:
                # Try to parse Oracle error details from response
                error_detail = self._parse_oracle_error(response.text)
                raise ERPError(f"Oracle server error: {error_detail}")
            elif response.status_code == 400:
                # Try to parse Oracle validation errors from response
                error_detail = self._parse_oracle_error(response.text)
                raise ERPError(f"Bad request - Oracle validation error: {error_detail}")
            elif not response.is_success:
                error_detail = self._parse_oracle_error(response.text)
                raise ERPError(f"HTTP {response.status_code}: {error_detail}")
            
            # Parse JSON response and check for Oracle-level errors
            try:
                result = response.json()
                # Check for Oracle-specific error indicators in successful HTTP responses
                self._check_oracle_response_errors(result)
                return result
            except Exception as e:
                raise ERPError(f"Invalid JSON response: {response.text}") from e
                
        except httpx.TimeoutException as e:
            raise ERPError("Request timeout. Oracle ERP may be unavailable or overloaded.") from e
        except httpx.RequestError as e:
            raise ERPError(f"Network error connecting to Oracle ERP: {str(e)}") from e
    
    async def get_with_finder(self, finder: str, **params) -> dict:
        """Execute a GET operation using Oracle's finder pattern.
        
        Args:
            finder: The finder name (e.g., 'ESSJobStatusRF')
            **params: Finder parameters as keyword arguments
            
        Returns:
            dict: Parsed JSON response from the API
            
        Raises:
            ERPError: For HTTP errors or invalid responses
        """
        # Build finder query string with semicolon-separated parameters
        # Format: ?finder=FinderName;param1=value1,param2=value2
        query_parts = [f"finder={finder}"]
        
        if params:
            # Join parameters with commas, then add to finder
            param_pairs = [f"{key}={value}" for key, value in params.items()]
            param_string = ",".join(param_pairs)
            query_parts[0] = f"finder={finder};{param_string}"
        
        query_string = "&".join(query_parts)
        url = f"{self.endpoint}?{query_string}"
        
        headers = {
            "Accept": "application/json"
        }
        
        try:
            response = await self.session.get(url, headers=headers)
            
            # Handle HTTP error status codes with Oracle-specific messages
            if response.status_code == 401:
                raise ERPError("Authentication failed. Check ERP_USERNAME and ERP_PASSWORD. Ensure the user has ErpIntegrationService privileges.")
            elif response.status_code == 403:
                raise ERPError("Access forbidden. The user may lack required privileges for finder operations.")
            elif response.status_code == 404:
                error_detail = self._parse_oracle_error(response.text)
                raise ERPError(f"ERP endpoint or finder '{finder}' not found. Check configuration and finder name. {error_detail}")
            elif response.status_code == 500:
                error_detail = self._parse_oracle_error(response.text)
                raise ERPError(f"Oracle server error: {error_detail}")
            elif response.status_code == 400:
                error_detail = self._parse_oracle_error(response.text)
                raise ERPError(f"Bad request - Invalid finder parameters for '{finder}': {error_detail}")
            elif not response.is_success:
                error_detail = self._parse_oracle_error(response.text)
                raise ERPError(f"HTTP {response.status_code}: {error_detail}")
            
            # Parse JSON response and check for Oracle-level errors
            try:
                result = response.json()
                # Check for Oracle-specific error indicators in successful HTTP responses
                self._check_oracle_response_errors(result)
                return result
            except Exception as e:
                raise ERPError(f"Invalid JSON response: {response.text}") from e
                
        except httpx.TimeoutException as e:
            raise ERPError("Request timeout. Oracle ERP may be unavailable or overloaded.") from e
        except httpx.RequestError as e:
            raise ERPError(f"Network error connecting to Oracle ERP: {str(e)}") from e
    
    def _parse_oracle_error(self, response_text: str) -> str:
        """Parse Oracle-specific error messages from response text.
        
        Args:
            response_text: Raw response text from Oracle API
            
        Returns:
            str: Parsed error message or original text if parsing fails
        """
        try:
            # Try to parse as JSON first
            error_data = None
            try:
                import json
                error_data = json.loads(response_text)
            except (json.JSONDecodeError, ValueError):
                # Not JSON, return original text
                return response_text
            
            # Common Oracle error response patterns
            error_messages = []
            
            # Check for standard Oracle REST API error format
            if isinstance(error_data, dict):
                # Oracle Fusion REST APIs often use these patterns
                if "title" in error_data:
                    error_messages.append(error_data["title"])
                if "detail" in error_data:
                    error_messages.append(error_data["detail"])
                if "o:errorDetails" in error_data:
                    details = error_data["o:errorDetails"]
                    if isinstance(details, list):
                        for detail in details:
                            if isinstance(detail, dict) and "detail" in detail:
                                error_messages.append(detail["detail"])
                # Check for validation errors
                if "errors" in error_data:
                    errors = error_data["errors"]
                    if isinstance(errors, list):
                        for error in errors:
                            if isinstance(error, dict):
                                if "message" in error:
                                    error_messages.append(error["message"])
                                elif "detail" in error:
                                    error_messages.append(error["detail"])
                # Check for Oracle-specific error codes
                if "errorCode" in error_data:
                    error_messages.append(f"Error Code: {error_data['errorCode']}")
                if "errorMessage" in error_data:
                    error_messages.append(error_data["errorMessage"])
            
            # Return parsed messages or original text
            if error_messages:
                return " | ".join(error_messages)
            else:
                return response_text
                
        except Exception:
            # If parsing fails, return original text
            return response_text
    
    def _check_oracle_response_errors(self, response_data: dict) -> None:
        """Check for Oracle-specific errors in successful HTTP responses.
        
        Args:
            response_data: Parsed JSON response data
            
        Raises:
            ERPError: If Oracle-level errors are found in the response
        """
        if not isinstance(response_data, dict):
            return
        
        # Check for Oracle error indicators in successful responses
        # Some Oracle APIs return HTTP 200 but include error details in the response
        
        # Check for error status in response
        if "status" in response_data:
            status = str(response_data["status"]).upper()
            if status in ["ERROR", "FAILED", "FAILURE"]:
                error_msg = response_data.get("message", "Unknown Oracle error")
                raise ERPError(f"Oracle operation failed: {error_msg}")
        
        # Check for Oracle Fusion specific error patterns
        if "faultcode" in response_data or "faultstring" in response_data:
            fault_code = response_data.get("faultcode", "Unknown")
            fault_string = response_data.get("faultstring", "Unknown error")
            raise ERPError(f"Oracle fault: {fault_code} - {fault_string}")
        
        # Check for validation errors in response
        if "validationErrors" in response_data:
            errors = response_data["validationErrors"]
            if errors:
                error_messages = []
                for error in errors:
                    if isinstance(error, dict):
                        msg = error.get("message", str(error))
                        error_messages.append(msg)
                    else:
                        error_messages.append(str(error))
                raise ERPError(f"Oracle validation errors: {'; '.join(error_messages)}")
        
        # Check for operation-specific error indicators
        if "OperationName" in response_data:
            # For ERP integration operations, check for specific error fields
            if "ErrorCode" in response_data and response_data["ErrorCode"]:
                error_code = response_data["ErrorCode"]
                error_msg = response_data.get("ErrorMessage", "Unknown error")
                raise ERPError(f"Oracle operation error {error_code}: {error_msg}")
            
            if "RequestStatus" in response_data:
                status = str(response_data["RequestStatus"]).upper()
                if status in ["ERROR", "FAILED", "FAILURE"]:
                    raise ERPError(f"Oracle request failed with status: {status}")

@lru_cache(maxsize=2)
def _get_rest_client() -> ERPRestClient:
    """Get cached REST client instance with comprehensive configuration validation."""
    
    # Validate required configuration
    missing_config = []
    if not ERP_BASE_URL:
        missing_config.append("ERP_BASE_URL")
    if not ERP_USERNAME:
        missing_config.append("ERP_USERNAME")
    if not ERP_PASSWORD:
        missing_config.append("ERP_PASSWORD")
    
    if missing_config:
        raise ERPError(f"Missing required configuration: {', '.join(missing_config)}. Set these environment variables and restart the server.")
    
    # Validate base URL format
    if not ERP_BASE_URL.startswith(("http://", "https://")):
        raise ERPError(f"Invalid ERP_BASE_URL format: {ERP_BASE_URL}. Must start with http:// or https://")
    
    # Validate that base URL looks like an Oracle Fusion URL
    if "oraclecloud.com" not in ERP_BASE_URL and "oracle.com" not in ERP_BASE_URL:
        # This is just a warning-level validation, not a hard error
        pass
    
    # Validate REST endpoint construction
    if not REST_ENDPOINT:
        raise ERPError("Failed to construct REST endpoint URL. Check ERP_BASE_URL configuration.")
    
    try:
        return ERPRestClient(
            base_url=ERP_BASE_URL,
            username=ERP_USERNAME,
            password=ERP_PASSWORD,
            verify_ssl=VERIFY_SSL
        )
    except Exception as e:
        raise ERPError(f"Failed to create REST client: {str(e)}") from e

async def _to_thread(func, *args, **kwargs):
    return await asyncio.to_thread(func, *args, **kwargs)

# ---------------------
# REST API Data Models
# ---------------------
class ERPRestRequest(BaseModel):
    """Base class for all ERP REST API requests."""
    
    operation_name: str = Field(..., alias="OperationName", description="The operation to perform")
    
    class Config:
        # Allow population by field name or alias
        populate_by_name = True
        # Use aliases when serializing to JSON
        by_alias = True
        # Validate assignment
        validate_assignment = True

class ERPRestResponse(BaseModel):
    """Base class for all ERP REST API responses."""
    
    operation_name: Optional[str] = Field(None, alias="OperationName")
    
    class Config:
        # Allow population by field name or alias
        populate_by_name = True
        # Use aliases when serializing to JSON
        by_alias = True

# Specific REST Request Models
class UploadFileToUCMRequest(ERPRestRequest):
    """Request model for uploadFileToUCM operation."""
    
    operation_name: str = Field("uploadFileToUCM", alias="OperationName")
    document_content: str = Field(..., alias="DocumentContent", description="Base64 encoded file content")
    content_type: str = Field(..., alias="ContentType", description="MIME type (e.g., text/csv, application/zip)")
    file_name: str = Field(..., alias="FileName", description="Name of the file")
    document_title: Optional[str] = Field(None, alias="DocumentTitle", description="Title for the document in UCM")
    document_author: Optional[str] = Field(None, alias="DocumentAuthor", description="Author of the document")
    document_security_group: Optional[str] = Field(None, alias="DocumentSecurityGroup", description="UCM Security Group")
    document_account: str = Field(..., alias="DocumentAccount", description="UCM Document Account (e.g., fin$/receivables$/import$)")
    document_id: Optional[int] = Field(None, alias="DocumentId", description="Optional document ID for updates")

class SubmitESSJobRequest(ERPRestRequest):
    """Request model for submitESSJobRequest operation."""
    
    operation_name: str = Field("submitESSJobRequest", alias="OperationName")
    job_package_name: str = Field(..., alias="JobPackageName", description="ESS job package name")
    job_def_name: str = Field(..., alias="JobDefName", description="ESS job definition name")
    ess_parameters: str = Field(..., alias="ESSParameters", description="Comma-separated parameter list")
    request_id: Optional[int] = Field(None, alias="ReqstId", description="Optional request ID")

class ImportBulkDataRequest(ERPRestRequest):
    """Request model for importBulkData operation (combines file upload and job submission)."""
    
    operation_name: str = Field("importBulkData", alias="OperationName")
    document_content: str = Field(..., alias="DocumentContent", description="Base64 encoded file content")
    content_type: str = Field(..., alias="ContentType", description="MIME type (e.g., text/csv, application/zip)")
    file_name: str = Field(..., alias="FileName", description="Name of the file")
    job_name: str = Field(..., alias="JobName", description="Combined job package and definition name")
    parameter_list: str = Field(..., alias="ParameterList", description="Comma-separated parameter list")

class ExportBulkDataRequest(ERPRestRequest):
    """Request model for exportBulkData operation."""
    
    operation_name: str = Field("exportBulkData", alias="OperationName")
    job_name: str = Field(..., alias="JobName", description="Combined job package and definition name")
    parameter_list: str = Field(..., alias="ParameterList", description="Comma-separated parameter list")

# Specific REST Response Models
class UploadFileToUCMResponse(ERPRestResponse):
    """Response model for uploadFileToUCM operation."""
    
    operation_name: str = Field("uploadFileToUCM", alias="OperationName")
    document_id: Optional[int] = Field(None, alias="DocumentId", description="UCM document ID")
    file_name: str = Field(..., alias="FileName", description="Name of the uploaded file")
    document_title: Optional[str] = Field(None, alias="DocumentTitle", description="Document title in UCM")
    content_type: Optional[str] = Field(None, alias="ContentType", description="MIME type of the file")

class SubmitESSJobResponse(ERPRestResponse):
    """Response model for submitESSJobRequest operation."""
    
    operation_name: str = Field("submitESSJobRequest", alias="OperationName")
    request_id: Optional[str] = Field(None, alias="ReqstId", description="ESS job request ID")
    request_status: Optional[str] = Field(None, alias="RequestStatus", description="Initial request status")

class ImportBulkDataResponse(ERPRestResponse):
    """Response model for importBulkData operation."""
    
    operation_name: str = Field("importBulkData", alias="OperationName")
    document_id: Optional[int] = Field(None, alias="DocumentId", description="UCM document ID")
    file_name: str = Field(..., alias="FileName", description="Name of the uploaded file")
    request_id: Optional[str] = Field(None, alias="ReqstId", description="ESS job request ID")
    request_status: Optional[str] = Field(None, alias="RequestStatus", description="Initial request status")

class ExportBulkDataResponse(ERPRestResponse):
    """Response model for exportBulkData operation."""
    
    operation_name: str = Field("exportBulkData", alias="OperationName")
    request_id: Optional[str] = Field(None, alias="ReqstId", description="ESS job request ID")
    request_status: Optional[str] = Field(None, alias="RequestStatus", description="Initial request status")

class ESSJobStatusResponse(ERPRestResponse):
    """Response model for ESS job status finder operations."""
    
    request_id: Optional[str] = Field(None, alias="ReqstId", description="ESS job request ID")
    status: Optional[str] = Field(None, alias="Status", description="Job status (e.g., WAIT, RUNNING, SUCCEEDED, ERROR)")
    percent_complete: Optional[int] = Field(None, alias="PercentComplete", description="Job completion percentage")
    start_time: Optional[str] = Field(None, alias="StartTime", description="Job start time")
    end_time: Optional[str] = Field(None, alias="EndTime", description="Job end time")

class DocumentResponse(ERPRestResponse):
    """Response model for document finder operations."""
    
    document_id: Optional[int] = Field(None, alias="DocumentId", description="UCM document ID")
    file_name: Optional[str] = Field(None, alias="FileName", description="Document file name")
    content_type: Optional[str] = Field(None, alias="ContentType", description="Document MIME type")
    document_title: Optional[str] = Field(None, alias="DocumentTitle", description="Document title")
    document_author: Optional[str] = Field(None, alias="DocumentAuthor", description="Document author")
    document_account: Optional[str] = Field(None, alias="DocumentAccount", description="UCM document account")

# ---------------------
# Pydantic models
# ---------------------
class SubmitESSJobInput(BaseModel):
    job_package_name: str = Field(..., description="e.g. oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader")
    job_definition_name: str = Field(..., description="e.g. FscmInterfaceLoader or ImportAutoInvoice")
    parameters: List[str] = Field(default_factory=list, description="Ordered parameter list expected by the ESS job")

class SubmitESSJobResult(BaseModel):
    request_id: int

class GetESSStatusInput(BaseModel):
    request_id: int

class GetESSStatusResult(BaseModel):
    status: str = Field(..., description="Job state as reported by ERP (e.g., WAIT, RUNNING, SUCCEEDED, ERROR)")
    percent_complete: Optional[int] = Field(None, description="If available")
    status_category: Optional[str] = Field(None, description="Status category: IN_PROGRESS, FINAL, or OTHER")
    is_terminal: bool = Field(False, description="True if job has reached a final state and won't change")
    requires_action: Optional[bool] = Field(None, description="True if job requires user/admin intervention")

class UploadToUCMInput(BaseModel):
    file_path: str = Field(..., description="Path on this host to the file to upload")
    file_name: Optional[str] = Field(None, description="Overrides the name shown in UCM; default = basename(file_path)")
    content_type: str = Field(..., description="MIME type, e.g. text/csv or application/zip")
    document_title: Optional[str] = None
    document_author: Optional[str] = None
    security_group: str = Field("FAFusionImportExport", description="UCM Security Group; FAFusionImportExport is typical for ERP imports")
    document_account: str = Field(..., description="UCM Document Account, e.g. fin/receivables/import (must match your module)")

class UploadToUCMResult(BaseModel):
    document_id: int
    file_name: str

class ImportBulkDataInput(BaseModel):
    file_path: str = Field(..., description="Path on this host to the file to upload")
    file_name: Optional[str] = Field(None, description="Overrides the name shown in UCM; default = basename(file_path)")
    content_type: str = Field(..., description="MIME type, e.g. text/csv or application/zip")
    job_name: str = Field(..., description="Combined job package and definition name. Format: 'package,definition'. Examples: 'oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss' for Auto Invoice Import, 'oracle/apps/ess/financials/generalLedger/programs/common,JournalImportLauncher' for GL Journal Import")
    parameters: List[str] = Field(default_factory=list, description="Ordered parameter list expected by the ESS job. Parameters vary by job type - consult Oracle documentation for your specific import job. Common parameters include business unit ID, source, import mode, etc.")

class ImportBulkDataResult(BaseModel):
    document_id: int
    file_name: str
    request_id: int

# ---------------------
# MCP server + tools
# ---------------------
app = FastMCP("erp-integration")

@app.tool()
async def upload_file_to_ucm(input: UploadToUCMInput, ctx: Context = None) -> UploadToUCMResult:
    """Upload a file into Fusion UCM via REST API uploadFileToUCM operation.
    Returns the created UCM document id.
    """
    client = _get_rest_client()

    path = input.file_path
    if not os.path.isfile(path):
        raise ERPError(f"File not found: {path}")

    with open(path, "rb") as f:
        data = f.read()

    file_name = input.file_name or os.path.basename(path)

    # Convert file content to Base64 encoding for REST API
    document_content = base64.b64encode(data).decode('utf-8')

    # Create REST API request payload with only fields accepted by Oracle API
    request_data = {
        "document_content": document_content,
        "content_type": input.content_type,
        "file_name": file_name,
        "document_account": input.document_account,
    }
    
    request_payload = UploadFileToUCMRequest(**request_data)

    # Execute REST POST operation
    async with client:
        # Exclude None values from the payload to avoid Oracle validation errors
        payload = request_payload.model_dump(by_alias=True, exclude_none=True)
        result = await client.post(payload)

    # Parse response and extract document ID
    response = UploadFileToUCMResponse(**result)
    
    if response.document_id is None:
        raise ERPError(f"Upload failed: no document ID returned in response: {result}")

    return UploadToUCMResult(document_id=response.document_id, file_name=response.file_name)


@app.tool()
async def submit_ess_job(input: SubmitESSJobInput, ctx: Context = None) -> SubmitESSJobResult:
    """Submit an ESS job via REST API submitESSJobRequest operation and return the request id.

    Pass the exact ordered parameter list required by your program. For example, to run
    'Load Interface File for Import' you must pass parameters per your module's documentation.
    """
    client = _get_rest_client()

    # Convert parameter list array to comma-separated string for REST API
    ess_parameters = ",".join(input.parameters)

    # Create REST API request payload
    request_payload = SubmitESSJobRequest(
        job_package_name=input.job_package_name,
        job_def_name=input.job_definition_name,
        ess_parameters=ess_parameters,
    )

    # Execute REST POST operation
    async with client:
        result = await client.post(request_payload.model_dump(by_alias=True))

    # Parse response and extract request ID
    response = SubmitESSJobResponse(**result)
    
    if response.request_id is None:
        raise ERPError(f"Job submission failed: no request ID returned in response: {result}")

    try:
        rid = int(response.request_id)
    except Exception as e:
        raise ERPError(f"Unexpected submitESSJobRequest response: {response.request_id!r}") from e

    return SubmitESSJobResult(request_id=rid)


@app.tool()
async def get_ess_status(input: GetESSStatusInput, ctx: Context = None) -> GetESSStatusResult:
    """Check the status of a submitted ESS job via REST API ESSJobStatusRF finder.
    
    Returns comprehensive status information including:
    - status: The current job status (e.g., SUCCEEDED, ERROR, RUNNING, WAIT)
    - status_category: IN_PROGRESS, FINAL, OTHER, or UNKNOWN
    - is_terminal: True if job has reached a final state and won't change
    - requires_action: True if job requires user/admin intervention
    - percent_complete: Job completion percentage (if available)
    
    Oracle Fusion ESS Status Categories:
    - IN_PROGRESS: WAIT, READY, RUNNING, BLOCKED, HOLD, etc.
    - FINAL: SUCCEEDED, ERROR, COMPLETED, WARNING, CANCELED, etc.
    - OTHER: ERROR AUTO-RETRY, ERROR MANUAL RECOVERY
    """
    client = _get_rest_client()

    # Use REST GET request with ESSJobStatusRF finder pattern
    # URL format: /erpintegrations?finder=ESSJobStatusRF;requestId={requestId}
    async with client:
        result = await client.get_with_finder("ESSJobStatusRF", requestId=input.request_id)

    # Handle JSON response from finder operation
    # Oracle finder APIs can return different response structures
    status_data = None
    
    if isinstance(result, dict):
        # Check for items array (typical finder response format)
        if "items" in result and result["items"]:
            status_data = result["items"][0]
        # Check for direct response (some finders return data directly)
        elif "Status" in result or "status" in result:
            status_data = result
        else:
            raise ERPError(f"Unexpected finder response format for request ID {input.request_id}: {result}")
    elif isinstance(result, list) and result:
        # Some finders return array directly
        status_data = result[0]
    else:
        raise ERPError(f"No status found for ESS job request ID {input.request_id}")
    
    # Extract status and percent complete fields with flexible field mapping
    # Oracle APIs may use different field names (RequestStatus, Status, status, etc.)
    status = (
        status_data.get("RequestStatus") or 
        status_data.get("Status") or 
        status_data.get("status") or 
        status_data.get("STATE") or 
        status_data.get("state") or 
        "UNKNOWN"
    )
    
    percent_complete = (
        status_data.get("PercentComplete") or 
        status_data.get("percentComplete") or 
        status_data.get("PERCENT_COMPLETE") or 
        status_data.get("percent_complete")
    )
    
    # Convert percent_complete to int if it exists
    if percent_complete is not None:
        try:
            percent_complete = int(percent_complete)
        except (ValueError, TypeError):
            percent_complete = None
    
    # Categorize the status and get additional information
    status_category, is_terminal, requires_action = categorize_ess_status(status)
    
    # Map response structure to enhanced GetESSStatusResult model
    return GetESSStatusResult(
        status=status, 
        percent_complete=percent_complete,
        status_category=status_category,
        is_terminal=is_terminal,
        requires_action=requires_action
    )


# Optional convenience: poll until terminal state (client can also do this)
class WaitForESSInput(BaseModel):
    request_id: int
    poll_seconds: int = Field(10, ge=2, le=120)
    timeout_seconds: int = Field(3600, ge=30)

# Oracle Fusion ESS Job Status Constants
# Based on Oracle Fusion ESS job status documentation

# In Progress Statuses - Jobs that are still running or waiting
ESS_IN_PROGRESS_STATUSES = {
    "WAIT", "WAITING",                    # Job is waiting for its turn to run
    "READY",                              # Job is ready to run but hasn't started yet
    "RUNNING",                            # Job is currently executing
    "PENDING VALIDATION",                 # Job is waiting for validation checks to complete
    "BLOCKED",                            # Job is blocked by another process or resource
    "HOLD",                               # Job is manually put on hold
    "CANCELING", "CANCELLING",            # Job is in the process of being canceled
    "PAUSING",                            # Job is temporarily paused
    "RESUMING"                            # Job is resuming after being paused
}

# Final Statuses - Jobs that have completed (successfully or with errors)
ESS_FINAL_STATUSES = {
    "COMPLETED",                          # Job has finished successfully
    "SUCCEEDED",                          # Similar to completed, but might have some non-critical warnings
    "WARNING",                            # Job completed with some warnings, but the main task was successful
    "ERROR",                              # Job failed to complete due to an error
    "CANCELED", "CANCELLED",              # Job was manually canceled by a user or administrator
    "EXPIRED",                            # Job's scheduled time has passed
    "SCHEDULE ENDED",                     # Scheduled process has completed all its iterations
    "FINISHED"                            # Job has completed, either successfully or with errors
}

# Other Statuses - Special states requiring attention
ESS_OTHER_STATUSES = {
    "ERROR AUTO-RETRY", "ERROR_AUTO_RETRY",     # Job encountered an error but is automatically retrying
    "ERROR MANUAL RECOVERY", "ERROR_MANUAL_RECOVERY"  # Job encountered an error requiring manual intervention
}

# All valid ESS statuses
ESS_ALL_STATUSES = ESS_IN_PROGRESS_STATUSES | ESS_FINAL_STATUSES | ESS_OTHER_STATUSES

# Terminal states for wait_for_ess_terminal function (jobs that won't change status)
TERMINAL_STATES = ESS_FINAL_STATUSES


def categorize_ess_status(status: str) -> tuple[str, bool, bool]:
    """
    Categorize an ESS job status and determine if it's terminal or requires action.
    
    Args:
        status: The ESS job status string
        
    Returns:
        tuple: (category, is_terminal, requires_action)
            - category: "IN_PROGRESS", "FINAL", "OTHER", or "UNKNOWN"
            - is_terminal: True if job won't change status
            - requires_action: True if user/admin intervention needed
    """
    if not status:
        return ("UNKNOWN", False, False)
    
    status_upper = status.upper()
    
    # Check status categories
    if status_upper in ESS_IN_PROGRESS_STATUSES:
        category = "IN_PROGRESS"
        is_terminal = False
        # These statuses typically require action
        requires_action = status_upper in {"HOLD", "BLOCKED", "ERROR AUTO-RETRY", "ERROR_AUTO_RETRY"}
        
    elif status_upper in ESS_FINAL_STATUSES:
        category = "FINAL"
        is_terminal = True
        # Error states may require investigation
        requires_action = status_upper in {"ERROR", "CANCELED", "CANCELLED", "EXPIRED"}
        
    elif status_upper in ESS_OTHER_STATUSES:
        category = "OTHER"
        is_terminal = False
        # These definitely require action
        requires_action = True
        
    else:
        category = "UNKNOWN"
        is_terminal = False
        requires_action = None  # Unknown if action is needed
    
    return (category, is_terminal, requires_action)

@app.tool()
async def wait_for_ess_terminal(input: WaitForESSInput, ctx: Context = None) -> GetESSStatusResult:
    """Poll get_ess_status until the job reaches a terminal state or timeout.
    
    Uses the REST API implementation via get_ess_status to monitor ESS job progress.
    Polls at the specified interval until the job reaches a terminal state or timeout occurs.
    """
    deadline = asyncio.get_event_loop().time() + input.timeout_seconds
    last: Optional[GetESSStatusResult] = None
    
    while True:
        try:
            # Use REST API implementation via get_ess_status
            last = await get_ess_status(GetESSStatusInput(request_id=input.request_id), ctx)
            
            # Check if job has reached a terminal state
            current_status = (last.status or "").upper()
            if current_status in TERMINAL_STATES:
                return last
                
            # Check for timeout
            if asyncio.get_event_loop().time() >= deadline:
                raise ERPError(f"Timed out waiting for ESS request {input.request_id}; last status={last.status}")
                
            # Wait before next poll
            await asyncio.sleep(input.poll_seconds)
            
        except ERPError:
            # Re-raise ERP errors (authentication, network, etc.)
            raise
        except Exception as e:
            # Handle unexpected errors during polling
            raise ERPError(f"Error polling ESS job status for request {input.request_id}: {str(e)}") from e


@app.tool()
async def import_bulk_data(input: ImportBulkDataInput, ctx: Context = None) -> ImportBulkDataResult:
    """Upload a file to UCM and submit an ESS job in a single operation via REST API importBulkData operation.
    
    This combines file upload and job submission into one atomic operation, which is more efficient
    than calling upload_file_to_ucm and submit_ess_job separately. The file is uploaded to UCM
    and an ESS job is immediately submitted to process it.
    
    Workflow:
    1. File is Base64-encoded and uploaded to UCM
    2. ESS job is immediately submitted to process the uploaded file
    3. Returns both UCM document ID and ESS job request ID
    
    Common job_name patterns:
    - Auto Invoice Import: "oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss"
    - GL Journal Import: "oracle/apps/ess/financials/generalLedger/programs/common,JournalImportLauncher"
    - Supplier Import: "oracle/apps/ess/financials/payables/suppliers/programs,SupplierImportProgram"
    - Customer Import: "oracle/apps/ess/financials/receivables/customers/programs,CustomerImportProgram"
    
    Use get_ess_status or wait_for_ess_terminal with the returned request_id to monitor job progress.
    
    Returns both the UCM document ID and the ESS job request ID for status monitoring.
    """
    client = _get_rest_client()

    path = input.file_path
    if not os.path.isfile(path):
        raise ERPError(f"File not found: {path}")

    with open(path, "rb") as f:
        data = f.read()

    file_name = input.file_name or os.path.basename(path)

    # Convert file content to Base64 encoding for REST API
    document_content = base64.b64encode(data).decode('utf-8')

    # Convert parameter list array to comma-separated string for REST API
    parameter_list = ",".join(input.parameters)

    # Create REST API request payload for importBulkData operation
    request_payload = ImportBulkDataRequest(
        document_content=document_content,
        content_type=input.content_type,
        file_name=file_name,
        job_name=input.job_name,
        parameter_list=parameter_list,
    )

    # Execute REST POST operation
    async with client:
        result = await client.post(request_payload.model_dump(by_alias=True))

    # Parse response and extract document ID and request ID
    response = ImportBulkDataResponse(**result)
    
    # For importBulkData, Oracle may not always return a document ID in the response
    # The operation combines file upload and job submission, so we may only get the job request ID
    if response.request_id is None:
        raise ERPError(f"Import bulk data failed: no request ID returned in response: {result}")

    try:
        rid = int(response.request_id)
    except Exception as e:
        raise ERPError(f"Unexpected importBulkData response request ID: {response.request_id!r}") from e

    # Use document ID if available, otherwise use 0 as placeholder
    doc_id = response.document_id if response.document_id is not None else 0

    return ImportBulkDataResult(
        document_id=doc_id, 
        file_name=response.file_name,
        request_id=rid
    )


# ---------------------
# Health tool (sanity)
# ---------------------
@app.tool()
async def ping(input: dict = None, ctx: Context = None) -> str:
    """Health check: returns 'pong' with base URL."""
    if not ERP_BASE_URL:
        return "pong (ERP not configured)"
    return f"pong ({ERP_BASE_URL})"


# ---------------------
# Server entrypoint
# ---------------------
if __name__ == "__main__":
    print("Starting MCP server 'erp-integration'…")
    if not (ERP_BASE_URL and ERP_USERNAME and ERP_PASSWORD):
        print("[WARN] ERP env not fully set. Set ERP_BASE_URL, ERP_USERNAME, ERP_PASSWORD before using tools.")
    app.run()
