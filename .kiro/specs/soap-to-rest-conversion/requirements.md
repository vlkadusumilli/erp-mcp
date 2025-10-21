# Requirements Document

## Introduction

This feature involves converting the existing Oracle ERP Integration MCP Server from SOAP-based web services to REST API endpoints. The current implementation uses SOAP with WS-Security for authentication and provides tools for uploading files to UCM, submitting ESS jobs, and checking job status. The conversion will maintain the same functionality while leveraging Oracle Fusion Cloud's REST APIs for better performance, simpler authentication, and modern API practices.

## Requirements

### Requirement 1

**User Story:** As a developer using the MCP server, I want the server to use REST APIs instead of SOAP so that I have better performance and simpler integration patterns.

#### Acceptance Criteria

1. WHEN the MCP server starts THEN it SHALL use REST API endpoints instead of SOAP WSDL
2. WHEN authentication is required THEN the system SHALL use OAuth 2.0 or Basic Authentication over HTTPS instead of WS-Security UsernameToken
3. WHEN making API calls THEN the system SHALL use HTTP methods (GET, POST, PUT, DELETE) with JSON payloads instead of SOAP XML

### Requirement 2

**User Story:** As a user of the upload functionality, I want to upload files to UCM via REST API so that the process is more efficient and reliable.

#### Acceptance Criteria

1. WHEN uploading a file to UCM THEN the system SHALL use Oracle's REST API endpoint `/fscmRestApi/resources/11.13.18.05/erpintegrations`
2. WHEN a file upload is successful THEN the system SHALL return the same document ID and file name as the current SOAP implementation
3. WHEN file upload parameters are provided THEN the system SHALL support the same parameters (content type, security group, document account, etc.)
4. WHEN uploading files THEN the system SHALL encode file content as Base64 in the DocumentContent field

### Requirement 3

**User Story:** As a user submitting ESS jobs, I want to use REST APIs for job submission so that I have better error handling and response times.

#### Acceptance Criteria

1. WHEN submitting an ESS job THEN the system SHALL use Oracle's REST API endpoint `/fscmRestApi/resources/11.13.18.05/erpintegrations`
2. WHEN job parameters are provided THEN the system SHALL format them as a comma-separated string in the ParameterList field
3. WHEN a job is submitted successfully THEN the system SHALL return a request ID (ReqstId) that can be used for status checking
4. WHEN using importBulkData operation THEN the system SHALL support combined file upload and job submission in a single API call

### Requirement 4

**User Story:** As a user checking job status, I want to query ESS job status via REST API so that I get real-time status updates efficiently.

#### Acceptance Criteria

1. WHEN checking ESS job status THEN the system SHALL use REST API endpoints instead of SOAP
2. WHEN status is retrieved THEN the system SHALL return the same status information (status, percent complete) as the current implementation
3. WHEN polling for job completion THEN the system SHALL maintain the same polling functionality with configurable intervals

### Requirement 5

**User Story:** As a system administrator, I want the same configuration options to work with REST APIs so that migration is seamless.

#### Acceptance Criteria

1. WHEN configuring the server THEN the system SHALL use the same environment variables (ERP_BASE_URL, ERP_USERNAME, ERP_PASSWORD)
2. WHEN SSL verification is configured THEN the system SHALL respect the ERP_VERIFY_SSL setting
3. WHEN the server starts THEN it SHALL provide clear error messages if configuration is missing or invalid

### Requirement 6

**User Story:** As an MCP client, I want the same tool interfaces to remain unchanged so that existing integrations continue to work.

#### Acceptance Criteria

1. WHEN calling MCP tools THEN the system SHALL maintain the same input and output schemas
2. WHEN using tool functions THEN the system SHALL provide the same function names and parameters
3. WHEN errors occur THEN the system SHALL provide equivalent error messages and handling

### Requirement 7

**User Story:** As a user wanting streamlined bulk data import, I want to use the importBulkData operation so that I can upload, load, and import data in a single API call.

#### Acceptance Criteria

1. WHEN using importBulkData THEN the system SHALL provide a new tool that combines file upload and ESS job submission
2. WHEN calling importBulkData THEN the system SHALL accept Base64-encoded file content, job name, and parameter list
3. WHEN importBulkData completes THEN the system SHALL return the request ID for status monitoring
4. WHEN using importBulkData THEN the system SHALL support the same file types and job parameters as separate operations