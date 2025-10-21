# Design Document

## Overview

This design outlines the conversion of the Oracle ERP Integration MCP Server from SOAP-based web services to REST API endpoints. The conversion will replace the current Zeep SOAP client with HTTP requests using the `httpx` library, while maintaining the same MCP tool interfaces and functionality.

The key change is moving from Oracle's ErpIntegrationService SOAP WSDL to the `/fscmRestApi/resources/11.13.18.05/erpintegrations` REST endpoint, which provides equivalent functionality with better performance and simpler integration patterns.

## Architecture

### Current Architecture (SOAP)
```
MCP Client → FastMCP Server → Zeep SOAP Client → Oracle WSDL → Oracle Fusion ERP
```

### New Architecture (REST)
```
MCP Client → FastMCP Server → httpx HTTP Client → Oracle REST API → Oracle Fusion ERP
```

### Authentication Changes
- **Current**: WS-Security UsernameToken with Zeep
- **New**: HTTP Basic Authentication with httpx (username/password in Authorization header)

### API Endpoint Changes
- **Current**: `{ERP_BASE_URL}/fscmService/ErpIntegrationService?WSDL`
- **New**: `{ERP_BASE_URL}/fscmRestApi/resources/11.13.18.05/erpintegrations`

## Components and Interfaces

### HTTP Client Component
Replace the Zeep-based SOAP client with an httpx-based REST client:

```python
class ERPRestClient:
    def __init__(self, base_url: str, username: str, password: str, verify_ssl: bool = True):
        self.base_url = base_url
        self.auth = (username, password)
        self.verify_ssl = verify_ssl
        self.session = httpx.AsyncClient(verify=verify_ssl, timeout=120.0)
    
    async def post(self, endpoint: str, payload: dict) -> dict:
        # Handle POST operations (uploadFileToUCM, submitESSJobRequest, importBulkData, exportBulkData)
        
    async def get_with_finder(self, finder: str, **params) -> dict:
        # Handle GET operations with finder patterns
        # e.g., finder="ESSJobStatusRF", requestId=123
        # Constructs URL: /erpintegrations?finder=ESSJobStatusRF;requestId=123
```

### Tool Interface Mapping

#### 1. upload_file_to_ucm → uploadFileToUCM REST operation
- **Current**: `client.service.uploadFileToUCM(...)`
- **New**: POST to `/erpintegrations` with `uploadFileToUCM` operation
- **Payload**: 
  ```json
  {
    "OperationName": "uploadFileToUCM",
    "DocumentContent": "BASE64_CONTENT",
    "DocumentAccount": "fin$/receivables$/import$",
    "ContentType": "zip",
    "FileName": "file.zip"
  }
  ```

#### 2. submit_ess_job → submitESSJobRequest REST operation
- **Current**: `client.service.submitESSJobRequest(...)`
- **New**: POST to `/erpintegrations` with `submitESSJobRequest` operation
- **Payload**:
  ```json
  {
    "OperationName": "submitESSJobRequest",
    "JobPackageName": "oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader",
    "JobDefName": "InterfaceLoaderController", 
    "ESSParameters": "1,74883,N,N"
  }
  ```

#### 3. get_ess_status → ESSJobStatusRF REST finder
- **Current**: `client.service.getESSJobStatus(requestId)`
- **New**: GET from `/erpintegrations?finder=ESSJobStatusRF;requestId={id}`
- **URL**: `https://host/fscmRestApi/resources/11.13.18.05/erpintegrations?finder=ESSJobStatusRF;requestId=1143449`

#### 4. New: import_bulk_data tool
- **Operation**: POST to `/erpintegrations` with `importBulkData` operation
- **Functionality**: Combines file upload, data loading, and import in single call
- **Payload**:
  ```json
  {
    "OperationName": "importBulkData",
    "DocumentContent": "BASE64_CONTENT",
    "ContentType": "zip",
    "FileName": "data.zip",
    "JobName": "oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss",
    "ParameterList": "204,LEGACY,2020-04-25,#NULL,#NULL,#NULL,1008,1008"
  }
  ```

#### 5. Additional REST operations available

**GET Operations (using finder patterns):**

- **getESSJobStatus (ESSJobStatusRF)**:
  - URL: `/erpintegrations?finder=ESSJobStatusRF;requestId={requestId}`
  - Purpose: Get job status and progress

- **downloadESSJobExecutionDetails (ESSJobExecutionDetailsRF)**:
  - URL: `/erpintegrations?finder=ESSJobExecutionDetailsRF;requestId={requestId},fileType=log`
  - URL: `/erpintegrations?finder=ESSJobExecutionDetailsRF;requestId={requestId},fileType=out`
  - Purpose: Download job execution logs and output files

- **getDocumentForDocumentId (DocumentRF)**:
  - URL: `/erpintegrations?finder=DocumentRF;docId={docId}`
  - Purpose: Retrieve uploaded documents by document ID

- **getESSExecutionDetails (ESSExecutionDetailsRF)**:
  - URL: `/financialCommonApi/resources/11.1.13/erpintegrations?finder=ESSExecutionDetailsRF;requestId={requestId}`
  - Purpose: Get detailed execution information for ESS jobs

**POST Operations:**

- **exportBulkData**: Export data via ESS job
  ```json
  {
    "OperationName": "exportBulkData",
    "JobName": "oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader,InterfaceLoaderPurge",
    "ParameterList": "48,1001"
  }
  ```

## Data Models

### REST Request Models
```python
class ERPRestRequest(BaseModel):
    operation_name: str = Field(..., alias="OperationName")
    
class ImportBulkDataRequest(ERPRestRequest):
    operation_name: str = Field("importBulkData", alias="OperationName")
    document_content: str = Field(..., alias="DocumentContent")  # Base64 encoded
    content_type: str = Field(..., alias="ContentType")
    file_name: str = Field(..., alias="FileName")
    job_name: str = Field(..., alias="JobName")
    parameter_list: str = Field(..., alias="ParameterList")  # Comma-separated

class UploadFileToUCMRequest(ERPRestRequest):
    operation_name: str = Field("uploadFileToUCM", alias="OperationName")
    document_content: str = Field(..., alias="DocumentContent")  # Base64 encoded
    content_type: str = Field(..., alias="ContentType")
    file_name: str = Field(..., alias="FileName")
    document_account: str = Field(..., alias="DocumentAccount")
    document_id: Optional[int] = Field(None, alias="DocumentId")

class SubmitESSJobRequest(ERPRestRequest):
    operation_name: str = Field("submitESSJobRequest", alias="OperationName")
    job_package_name: str = Field(..., alias="JobPackageName")
    job_def_name: str = Field(..., alias="JobDefName")
    ess_parameters: str = Field(..., alias="ESSParameters")  # Comma-separated
    request_id: Optional[int] = Field(None, alias="ReqstId")

class ExportBulkDataRequest(ERPRestRequest):
    operation_name: str = Field("exportBulkData", alias="OperationName")
    job_name: str = Field(..., alias="JobName")
    parameter_list: str = Field(..., alias="ParameterList")
```

### REST Response Models
```python
class ERPRestResponse(BaseModel):
    operation_name: str = Field(..., alias="OperationName")
    request_id: Optional[str] = Field(None, alias="ReqstId")
    
class ImportBulkDataResponse(ERPRestResponse):
    document_id: Optional[int] = Field(None, alias="DocumentId")
    file_name: str = Field(..., alias="FileName")
    request_status: Optional[str] = Field(None, alias="RequestStatus")
```

## Error Handling

### HTTP Error Mapping
- **401 Unauthorized**: Invalid credentials → ERPError with authentication message
- **404 Not Found**: Invalid endpoint → ERPError with configuration message  
- **500 Server Error**: Oracle internal error → ERPError with server message
- **Timeout**: Network timeout → ERPError with timeout message

### Response Validation
- Validate JSON response structure
- Handle missing or null fields gracefully
- Provide meaningful error messages for malformed responses

## Testing Strategy

### Unit Tests
- Mock httpx responses for each REST operation
- Test error handling for various HTTP status codes
- Validate request payload formatting (Base64 encoding, parameter lists)
- Test authentication header generation

### Integration Tests  
- Test against Oracle Fusion development environment
- Verify file upload with actual files
- Test ESS job submission and status checking
- Validate importBulkData end-to-end workflow

### Compatibility Tests
- Ensure MCP tool interfaces remain unchanged
- Verify same input/output schemas work
- Test error message compatibility

## Migration Strategy

### Phase 1: Infrastructure Changes
1. Replace Zeep dependency with httpx
2. Implement ERPRestClient class
3. Update authentication mechanism
4. Create REST request/response models

### Phase 2: Tool Conversion
1. Convert upload_file_to_ucm to REST
2. Convert submit_ess_job to REST  
3. Convert get_ess_status to REST
4. Add new import_bulk_data tool

### Phase 3: Testing & Validation
1. Unit test coverage for all tools
2. Integration testing with Oracle environment
3. Performance comparison with SOAP version
4. Documentation updates

## Configuration Changes

### Environment Variables (No Changes)
- `ERP_BASE_URL`: Base URL for Oracle Fusion instance
- `ERP_USERNAME`: Integration user credentials
- `ERP_PASSWORD`: Integration user password  
- `ERP_VERIFY_SSL`: SSL verification setting

### Dependency Updates
- **Remove**: `zeep==4.3.1`
- **Add**: `httpx>=0.24.0`
- **Keep**: `mcp[server]>=1.1.0`, `pydantic==2.*`, `python-dotenv`

## Performance Considerations

### Expected Improvements
- **Reduced overhead**: No SOAP XML parsing/generation
- **Smaller payloads**: JSON vs SOAP XML
- **Better connection pooling**: httpx async client
- **Faster authentication**: HTTP Basic vs WS-Security

### Monitoring Points
- Request/response times for each operation
- File upload performance for large files
- Memory usage during Base64 encoding
- Connection pool efficiency