# Implementation Plan

## Current Status
The existing implementation is a fully functional SOAP-based MCP server using zeep for Oracle ERP integration. All core functionality (file upload, ESS job submission, status checking) is working with SOAP. The task is to convert this to REST APIs while maintaining the same MCP tool interfaces.

## Key Changes Needed
1. Replace zeep SOAP client with httpx REST client
2. Convert SOAP operations to REST API calls
3. Update authentication from WS-Security to HTTP Basic Auth
4. Add new importBulkData operation
5. Maintain existing MCP tool interfaces for backward compatibility

- [x] 1. Update dependencies and imports
  - Remove zeep dependency from requirements and imports
  - Add httpx dependency for async HTTP client
  - Update import statements to replace zeep with httpx
  - _Requirements: 1.1, 1.2_
  - **Status**: Current code still uses zeep, requests, and SOAP - needs full conversion to httpx

- [x] 2. Create REST client infrastructure
  - [x] 2.1 Implement ERPRestClient class with httpx
    - Create ERPRestClient class with async httpx client
    - Implement HTTP Basic Authentication setup
    - Add connection pooling and timeout configuration
    - _Requirements: 1.1, 1.2, 5.1, 5.2_

  - [x] 2.2 Implement POST operation method
    - Create async post method for REST operations
    - Add proper JSON payload handling and Content-Type headers
    - Implement error handling for HTTP status codes
    - _Requirements: 1.3, 2.1, 3.1_

  - [x] 2.3 Implement GET finder operation method
    - Create async get_with_finder method for finder pattern URLs
    - Build query string with finder parameters (semicolon-separated)
    - Handle response parsing for finder operations
    - _Requirements: 4.1, 4.2_

- [x] 3. Create REST request/response data models
  - [x] 3.1 Define base REST request models
    - Create ERPRestRequest base class with OperationName field
    - Implement Pydantic field aliases for Oracle API naming conventions
    - Add JSON serialization configuration
    - _Requirements: 6.1, 6.2_

  - [x] 3.2 Implement specific operation request models
    - Create UploadFileToUCMRequest model with DocumentContent, FileName, etc.
    - Create SubmitESSJobRequest model with JobPackageName, JobDefName, ESSParameters
    - Create ImportBulkDataRequest model combining file and job parameters
    - _Requirements: 2.3, 3.2, 7.2_

  - [x] 3.3 Define REST response models
    - Create base ERPRestResponse with common fields
    - Implement response models for each operation type
    - Add proper field mapping for Oracle response structure
    - _Requirements: 2.2, 3.3, 7.3_

- [x] 4. Convert upload_file_to_ucm tool to REST
  - [x] 4.1 Replace SOAP client calls with REST API
    - Remove zeep client.service.uploadFileToUCM call
    - Implement REST POST to /erpintegrations with uploadFileToUCM operation
    - Convert file content to Base64 encoding for DocumentContent field
    - _Requirements: 2.1, 2.4_

  - [x] 4.2 Update request payload formatting
    - Map existing parameters to REST API payload structure
    - Handle DocumentAccount, ContentType, FileName fields properly
    - Maintain backward compatibility with existing input schema
    - _Requirements: 2.3, 6.1, 6.2_

  - [x] 4.3 Update response handling
    - Parse JSON response instead of SOAP XML
    - Extract document ID from REST response structure
    - Maintain same output schema for MCP tool interface
    - _Requirements: 2.2, 6.1, 6.3_

- [x] 5. Convert submit_ess_job tool to REST
  - [x] 5.1 Replace SOAP submitESSJobRequest with REST
    - Remove zeep client.service.submitESSJobRequest call
    - Implement REST POST with submitESSJobRequest operation
    - Map job package name and definition name to REST payload
    - _Requirements: 3.1, 3.2_

  - [x] 5.2 Convert parameter list formatting
    - Transform parameter list array to comma-separated ESSParameters string
    - Handle parameter validation and formatting
    - Maintain existing parameter input structure
    - _Requirements: 3.2, 6.2_

  - [x] 5.3 Update response parsing
    - Extract request ID from REST JSON response
    - Handle ReqstId field mapping
    - Maintain same SubmitESSJobResult output schema
    - _Requirements: 3.3, 6.1_

- [x] 6. Convert get_ess_status tool to REST
  - [x] 6.1 Replace SOAP getESSJobStatus with REST finder
    - Remove zeep client.service.getESSJobStatus call
    - Implement GET request with ESSJobStatusRF finder pattern
    - Build finder URL with requestId parameter
    - _Requirements: 4.1, 4.2_

  - [x] 6.2 Parse finder response format
    - Handle JSON response from finder operation
    - Extract status and percent complete fields
    - Map response structure to existing GetESSStatusResult model
    - _Requirements: 4.2, 6.1_

- [x] 7. Implement new import_bulk_data tool
  - [x] 7.1 Create importBulkData MCP tool function
    - Define new MCP tool with @app.tool() decorator
    - Create input model for combined file upload and job submission
    - Implement tool function signature and documentation
    - _Requirements: 7.1, 7.2_

  - [x] 7.2 Implement importBulkData REST operation
    - Create REST POST request with importBulkData operation
    - Combine file content (Base64), job name, and parameter list in payload
    - Handle file encoding and job parameter formatting
    - _Requirements: 7.2, 7.4_

  - [x] 7.3 Add response handling for importBulkData
    - Parse combined response with document ID and request ID
    - Return structured result for status monitoring
    - Maintain consistent error handling patterns
    - _Requirements: 7.3, 6.3_

- [x] 8. Update client factory and configuration
  - [x] 8.1 Replace _get_client function with REST client factory
    - Remove zeep Client and WSDL-based initialization
    - Implement _get_rest_client function using ERPRestClient
    - Update caching decorator for REST client instance
    - _Requirements: 1.1, 5.1, 5.2_

  - [x] 8.2 Update configuration validation and error handling
    - Remove WSDL_PATH configuration and validation
    - Update base URL validation for REST endpoint
    - Add HTTP status code error mapping (401, 404, 500, 400)
    - Implement Oracle-specific error response parsing
    - _Requirements: 5.1, 5.3, 1.3, 6.3_

- [x] 9. Update wait_for_ess_terminal tool
  - [x] 9.1 Update polling logic for REST API
    - Modify wait_for_ess_terminal to use new get_ess_status REST implementation
    - Ensure polling intervals and timeout logic remain unchanged
    - Test terminal state detection with REST responses
    - _Requirements: 4.1, 6.1_

- [x] 10. Update wait_for_ess_terminal tool
  - [x] 10.1 Update polling logic for REST API
    - Modify wait_for_ess_terminal to use new get_ess_status REST implementation
    - Ensure polling intervals and timeout logic remain unchanged
    - Test terminal state detection with REST responses
    - _Requirements: 4.1, 6.1_

- [x] 11. Write unit tests for REST implementation
  - [x] 11.1 Create basic unit tests for REST operations
    - Mock httpx responses for uploadFileToUCM, submitESSJobRequest, getESSJobStatus
    - Test Base64 encoding and parameter formatting
    - Validate MCP tool interface compatibility
    - _Requirements: 1.1, 2.1, 3.1, 4.1, 6.1_

  - [x] 11.2 Test new importBulkData operation
    - Mock REST POST response for importBulkData operation
    - Test combined file upload and job submission payload
    - Validate response parsing for document ID and request ID
    - _Requirements: 7.1, 7.2, 7.3_

- [x] 12. Test REST implementation with Oracle environment
  - [x] 12.1 Test core operations against Oracle Fusion
    - Test uploadFileToUCM with actual file upload
    - Test submitESSJobRequest with real job submission
    - Test getESSJobStatus with actual job monitoring
    - _Requirements: 2.1, 3.1, 4.1_

  - [x] 12.2 Test new importBulkData operation
    - Test end-to-end bulk data import workflow
    - Validate combined file upload and job execution
    - _Requirements: 7.1, 7.2, 7.3_

- [x] 13. Update documentation and dependencies
  - [x] 13.1 Update installation instructions and dependencies
    - Remove zeep from pip install command in docstring
    - Add httpx to dependency list and update version requirements
    - Update inline code documentation for REST operations
    - _Requirements: 1.1, 6.1, 6.2_

  - [x] 13.2 Document new importBulkData functionality
    - Add usage examples for importBulkData operation
    - Document combined file upload and job submission workflow
    - Update MCP tool documentation with new operation
    - _Requirements: 7.1, 7.2_