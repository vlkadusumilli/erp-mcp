"""
Unit tests for Oracle ERP Integration MCP Server REST implementation.

Tests the REST API client, data models, and MCP tool interfaces to ensure
compatibility with the previous SOAP implementation while validating the
new REST functionality.
"""
import asyncio
import base64
import json
import os
import tempfile
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, Any

import pytest
import httpx

# Import the modules under test
from erp_integration_mcp_server import (
    ERPRestClient,
    ERPError,
    UploadFileToUCMRequest,
    SubmitESSJobRequest,
    ImportBulkDataRequest,
    UploadFileToUCMResponse,
    SubmitESSJobResponse,
    ImportBulkDataResponse,
    ESSJobStatusResponse,
    upload_file_to_ucm,
    submit_ess_job,
    get_ess_status,
    import_bulk_data,
    wait_for_ess_terminal,
    UploadToUCMInput,
    SubmitESSJobInput,
    GetESSStatusInput,
    ImportBulkDataInput,
    WaitForESSInput,
    _get_rest_client,
)


class TestERPRestClient:
    """Test the ERPRestClient class functionality."""
    
    def test_client_initialization_success(self):
        """Test successful client initialization with valid parameters."""
        client = ERPRestClient(
            base_url="https://test.oraclecloud.com",
            username="testuser",
            password="testpass",
            verify_ssl=True
        )
        
        assert client.base_url == "https://test.oraclecloud.com"
        assert client.username == "testuser"
        assert client.password == "testpass"
        assert client.verify_ssl is True
        assert client.auth == ("testuser", "testpass")
        assert client.endpoint == "https://test.oraclecloud.com/fscmRestApi/resources/11.13.18.05/erpintegrations"
    
    def test_client_initialization_strips_trailing_slash(self):
        """Test that trailing slashes are removed from base URL."""
        client = ERPRestClient(
            base_url="https://test.oraclecloud.com/",
            username="testuser",
            password="testpass"
        )
        
        assert client.base_url == "https://test.oraclecloud.com"
        assert client.endpoint == "https://test.oraclecloud.com/fscmRestApi/resources/11.13.18.05/erpintegrations"
    
    def test_client_initialization_invalid_base_url(self):
        """Test client initialization with invalid base URL."""
        with pytest.raises(ERPError, match="Invalid base_url format"):
            ERPRestClient(
                base_url="invalid-url",
                username="testuser",
                password="testpass"
            )
    
    def test_client_initialization_empty_parameters(self):
        """Test client initialization with empty required parameters."""
        with pytest.raises(ERPError, match="base_url cannot be empty"):
            ERPRestClient(base_url="", username="testuser", password="testpass")
        
        with pytest.raises(ERPError, match="username cannot be empty"):
            ERPRestClient(base_url="https://test.com", username="", password="testpass")
        
        with pytest.raises(ERPError, match="password cannot be empty"):
            ERPRestClient(base_url="https://test.com", username="testuser", password="")
    
    @pytest.mark.asyncio
    async def test_post_success(self):
        """Test successful POST operation."""
        client = ERPRestClient(
            base_url="https://test.oraclecloud.com",
            username="testuser",
            password="testpass"
        )
        
        # Mock successful response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.is_success = True
        mock_response.json.return_value = {
            "OperationName": "uploadFileToUCM",
            "DocumentId": 12345,
            "FileName": "test.csv"
        }
        
        with patch.object(client.session, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            payload = {"OperationName": "uploadFileToUCM", "FileName": "test.csv"}
            result = await client.post(payload)
            
            assert result["OperationName"] == "uploadFileToUCM"
            assert result["DocumentId"] == 12345
            assert result["FileName"] == "test.csv"
            
            # Verify the request was made correctly
            mock_post.assert_called_once_with(
                client.endpoint,
                json=payload,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json"
                }
            )
    
    @pytest.mark.asyncio
    async def test_post_authentication_error(self):
        """Test POST operation with authentication error."""
        client = ERPRestClient(
            base_url="https://test.oraclecloud.com",
            username="testuser",
            password="testpass"
        )
        
        # Mock 401 response
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.is_success = False
        
        with patch.object(client.session, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            with pytest.raises(ERPError, match="Authentication failed"):
                await client.post({"OperationName": "test"})
    
    @pytest.mark.asyncio
    async def test_post_server_error_with_oracle_details(self):
        """Test POST operation with server error and Oracle error details."""
        client = ERPRestClient(
            base_url="https://test.oraclecloud.com",
            username="testuser",
            password="testpass"
        )
        
        # Mock 500 response with Oracle error details
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.is_success = False
        mock_response.text = json.dumps({
            "title": "Internal Server Error",
            "detail": "Database connection failed",
            "o:errorDetails": [
                {"detail": "ORA-12541: TNS:no listener"}
            ]
        })
        
        with patch.object(client.session, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            with pytest.raises(ERPError, match="Oracle server error.*Internal Server Error.*Database connection failed.*ORA-12541"):
                await client.post({"OperationName": "test"})
    
    @pytest.mark.asyncio
    async def test_get_with_finder_success(self):
        """Test successful GET operation with finder pattern."""
        client = ERPRestClient(
            base_url="https://test.oraclecloud.com",
            username="testuser",
            password="testpass"
        )
        
        # Mock successful response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.is_success = True
        mock_response.json.return_value = {
            "items": [{
                "ReqstId": "123456",
                "Status": "SUCCEEDED",
                "PercentComplete": 100
            }]
        }
        
        with patch.object(client.session, 'get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            
            result = await client.get_with_finder("ESSJobStatusRF", requestId="123456")
            
            assert "items" in result
            assert result["items"][0]["Status"] == "SUCCEEDED"
            
            # Verify the URL was constructed correctly
            expected_url = f"{client.endpoint}?finder=ESSJobStatusRF;requestId=123456"
            mock_get.assert_called_once_with(
                expected_url,
                headers={"Accept": "application/json"}
            )
    
    @pytest.mark.asyncio
    async def test_get_with_finder_multiple_params(self):
        """Test GET operation with multiple finder parameters."""
        client = ERPRestClient(
            base_url="https://test.oraclecloud.com",
            username="testuser",
            password="testpass"
        )
        
        # Mock successful response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.is_success = True
        mock_response.json.return_value = {"items": []}
        
        with patch.object(client.session, 'get', new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response
            
            await client.get_with_finder("TestFinder", param1="value1", param2="value2")
            
            # Verify the URL was constructed correctly with multiple parameters
            expected_url = f"{client.endpoint}?finder=TestFinder;param1=value1,param2=value2"
            mock_get.assert_called_once_with(
                expected_url,
                headers={"Accept": "application/json"}
            )
    
    @pytest.mark.asyncio
    async def test_timeout_error(self):
        """Test handling of timeout errors."""
        client = ERPRestClient(
            base_url="https://test.oraclecloud.com",
            username="testuser",
            password="testpass"
        )
        
        with patch.object(client.session, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.side_effect = httpx.TimeoutException("Request timeout")
            
            with pytest.raises(ERPError, match="Request timeout.*Oracle ERP may be unavailable"):
                await client.post({"OperationName": "test"})
    
    def test_parse_oracle_error_json_format(self):
        """Test parsing of Oracle error responses in JSON format."""
        client = ERPRestClient(
            base_url="https://test.oraclecloud.com",
            username="testuser",
            password="testpass"
        )
        
        # Test standard Oracle error format
        error_json = json.dumps({
            "title": "Validation Error",
            "detail": "Invalid parameter value",
            "o:errorDetails": [
                {"detail": "Parameter 'amount' must be positive"}
            ]
        })
        
        result = client._parse_oracle_error(error_json)
        assert "Validation Error" in result
        assert "Invalid parameter value" in result
        assert "Parameter 'amount' must be positive" in result
    
    def test_parse_oracle_error_non_json(self):
        """Test parsing of non-JSON error responses."""
        client = ERPRestClient(
            base_url="https://test.oraclecloud.com",
            username="testuser",
            password="testpass"
        )
        
        # Test plain text error
        error_text = "Internal Server Error: Database unavailable"
        result = client._parse_oracle_error(error_text)
        assert result == error_text


class TestDataModels:
    """Test the REST API data models."""
    
    def test_upload_file_request_model(self):
        """Test UploadFileToUCMRequest model validation and serialization."""
        request = UploadFileToUCMRequest(
            document_content="dGVzdCBjb250ZW50",  # Base64 for "test content"
            content_type="text/csv",
            file_name="test.csv",
            document_account="fin$/receivables$/import$"
        )
        
        # Test field aliases work correctly
        data = request.model_dump(by_alias=True)
        assert data["OperationName"] == "uploadFileToUCM"
        assert data["DocumentContent"] == "dGVzdCBjb250ZW50"
        assert data["ContentType"] == "text/csv"
        assert data["FileName"] == "test.csv"
        assert data["DocumentAccount"] == "fin$/receivables$/import$"
    
    def test_submit_ess_job_request_model(self):
        """Test SubmitESSJobRequest model validation and serialization."""
        request = SubmitESSJobRequest(
            job_package_name="oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader",
            job_def_name="InterfaceLoaderController",
            ess_parameters="1,74883,N,N"
        )
        
        # Test field aliases work correctly
        data = request.model_dump(by_alias=True)
        assert data["OperationName"] == "submitESSJobRequest"
        assert data["JobPackageName"] == "oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader"
        assert data["JobDefName"] == "InterfaceLoaderController"
        assert data["ESSParameters"] == "1,74883,N,N"
    
    def test_import_bulk_data_request_model(self):
        """Test ImportBulkDataRequest model validation and serialization."""
        request = ImportBulkDataRequest(
            document_content="dGVzdCBjb250ZW50",
            content_type="application/zip",
            file_name="data.zip",
            job_name="oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss",
            parameter_list="204,LEGACY,2020-04-25,#NULL,#NULL,#NULL,1008,1008"
        )
        
        # Test field aliases work correctly
        data = request.model_dump(by_alias=True)
        assert data["OperationName"] == "importBulkData"
        assert data["DocumentContent"] == "dGVzdCBjb250ZW50"
        assert data["ContentType"] == "application/zip"
        assert data["FileName"] == "data.zip"
        assert data["JobName"] == "oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss"
        assert data["ParameterList"] == "204,LEGACY,2020-04-25,#NULL,#NULL,#NULL,1008,1008"
    
    def test_response_model_parsing(self):
        """Test response model parsing from Oracle API responses."""
        # Test UploadFileToUCMResponse
        response_data = {
            "OperationName": "uploadFileToUCM",
            "DocumentId": 12345,
            "FileName": "test.csv",
            "ContentType": "text/csv"
        }
        
        response = UploadFileToUCMResponse(**response_data)
        assert response.operation_name == "uploadFileToUCM"
        assert response.document_id == 12345
        assert response.file_name == "test.csv"
        assert response.content_type == "text/csv"
        
        # Test SubmitESSJobResponse
        job_response_data = {
            "OperationName": "submitESSJobRequest",
            "ReqstId": "789012",
            "RequestStatus": "SUBMITTED"
        }
        
        job_response = SubmitESSJobResponse(**job_response_data)
        assert job_response.operation_name == "submitESSJobRequest"
        assert job_response.request_id == "789012"
        assert job_response.request_status == "SUBMITTED"


class TestBase64Encoding:
    """Test Base64 encoding functionality used in file uploads."""
    
    def test_base64_encoding_text_file(self):
        """Test Base64 encoding of text file content."""
        test_content = "Name,Amount,Date\nJohn Doe,100.50,2024-01-15\nJane Smith,250.75,2024-01-16"
        
        # Encode to Base64
        encoded = base64.b64encode(test_content.encode('utf-8')).decode('utf-8')
        
        # Verify we can decode it back
        decoded = base64.b64decode(encoded).decode('utf-8')
        assert decoded == test_content
        
        # Verify the encoded string is valid Base64
        assert isinstance(encoded, str)
        assert len(encoded) > 0
    
    def test_base64_encoding_binary_file(self):
        """Test Base64 encoding of binary file content."""
        # Create a small binary content (simulating a ZIP file header)
        binary_content = b'\x50\x4b\x03\x04\x14\x00\x00\x00\x08\x00'
        
        # Encode to Base64
        encoded = base64.b64encode(binary_content).decode('utf-8')
        
        # Verify we can decode it back
        decoded = base64.b64decode(encoded)
        assert decoded == binary_content
        
        # Verify the encoded string is valid Base64
        assert isinstance(encoded, str)
        assert len(encoded) > 0


class TestParameterFormatting:
    """Test parameter list formatting for ESS jobs."""
    
    def test_parameter_list_conversion(self):
        """Test conversion of parameter list to comma-separated string."""
        # Test typical ESS job parameters
        parameters = ["1", "74883", "N", "N"]
        formatted = ",".join(parameters)
        assert formatted == "1,74883,N,N"
        
        # Test parameters with special values
        parameters_with_nulls = ["204", "LEGACY", "2020-04-25", "#NULL", "#NULL", "#NULL", "1008", "1008"]
        formatted_nulls = ",".join(parameters_with_nulls)
        assert formatted_nulls == "204,LEGACY,2020-04-25,#NULL,#NULL,#NULL,1008,1008"
        
        # Test empty parameter list
        empty_params = []
        formatted_empty = ",".join(empty_params)
        assert formatted_empty == ""
        
        # Test single parameter
        single_param = ["SINGLE_VALUE"]
        formatted_single = ",".join(single_param)
        assert formatted_single == "SINGLE_VALUE"


@pytest.fixture
def mock_context():
    """Create a mock MCP context for testing."""
    return MagicMock()


@pytest.fixture
def temp_test_file():
    """Create a temporary test file for upload testing."""
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
        f.write("Name,Amount,Date\n")
        f.write("John Doe,100.50,2024-01-15\n")
        f.write("Jane Smith,250.75,2024-01-16\n")
        temp_path = f.name
    
    yield temp_path
    
    # Cleanup
    if os.path.exists(temp_path):
        os.unlink(temp_path)


class TestMCPToolInterfaces:
    """Test MCP tool interfaces maintain compatibility."""
    
    @pytest.mark.asyncio
    async def test_upload_file_to_ucm_tool(self, mock_context, temp_test_file):
        """Test upload_file_to_ucm MCP tool interface."""
        # Mock the REST client and response
        mock_response = {
            "OperationName": "uploadFileToUCM",
            "DocumentId": 12345,
            "FileName": "test.csv"
        }
        
        with patch('erp_integration_mcp_server._get_rest_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_response
            mock_get_client.return_value = mock_client
            
            # Test the tool
            input_data = UploadToUCMInput(
                file_path=temp_test_file,
                content_type="text/csv",
                document_account="fin$/receivables$/import$"
            )
            
            result = await upload_file_to_ucm(input_data, mock_context)
            
            # Verify the result matches expected schema
            assert result.document_id == 12345
            assert result.file_name == "test.csv"
            
            # Verify the REST client was called correctly
            mock_client.post.assert_called_once()
            call_args = mock_client.post.call_args[0][0]
            
            # Verify Base64 encoding was applied
            assert "DocumentContent" in call_args
            assert isinstance(call_args["DocumentContent"], str)
            
            # Verify we can decode the Base64 content
            decoded_content = base64.b64decode(call_args["DocumentContent"]).decode('utf-8')
            assert "Name,Amount,Date" in decoded_content
    
    @pytest.mark.asyncio
    async def test_submit_ess_job_tool(self, mock_context):
        """Test submit_ess_job MCP tool interface."""
        # Mock the REST client and response
        mock_response = {
            "OperationName": "submitESSJobRequest",
            "ReqstId": "789012"
        }
        
        with patch('erp_integration_mcp_server._get_rest_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_response
            mock_get_client.return_value = mock_client
            
            # Test the tool
            input_data = SubmitESSJobInput(
                job_package_name="oracle/apps/ess/financials/commonModules/shared/common/interfaceLoader",
                job_definition_name="InterfaceLoaderController",
                parameters=["1", "74883", "N", "N"]
            )
            
            result = await submit_ess_job(input_data, mock_context)
            
            # Verify the result matches expected schema
            assert result.request_id == 789012
            
            # Verify the REST client was called correctly
            mock_client.post.assert_called_once()
            call_args = mock_client.post.call_args[0][0]
            
            # Verify parameter formatting
            assert call_args["ESSParameters"] == "1,74883,N,N"
            assert call_args["OperationName"] == "submitESSJobRequest"
    
    @pytest.mark.asyncio
    async def test_get_ess_status_tool(self, mock_context):
        """Test get_ess_status MCP tool interface."""
        # Mock the REST client and response
        mock_response = {
            "items": [{
                "ReqstId": "123456",
                "Status": "SUCCEEDED",
                "PercentComplete": 100
            }]
        }
        
        with patch('erp_integration_mcp_server._get_rest_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.get_with_finder.return_value = mock_response
            mock_get_client.return_value = mock_client
            
            # Test the tool
            input_data = GetESSStatusInput(request_id=123456)
            
            result = await get_ess_status(input_data, mock_context)
            
            # Verify the result matches expected schema
            assert result.status == "SUCCEEDED"
            assert result.percent_complete == 100
            
            # Verify the REST client was called correctly
            mock_client.get_with_finder.assert_called_once_with(
                "ESSJobStatusRF",
                requestId=123456
            )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])


class TestImportBulkDataOperation:
    """Test the new importBulkData operation functionality."""
    
    @pytest.mark.asyncio
    async def test_import_bulk_data_tool_success(self, mock_context, temp_test_file):
        """Test import_bulk_data MCP tool with successful response."""
        # Mock the REST client and response for importBulkData
        mock_response = {
            "OperationName": "importBulkData",
            "DocumentId": 98765,
            "FileName": "bulk_data.csv",
            "ReqstId": "456789",
            "RequestStatus": "SUBMITTED"
        }
        
        with patch('erp_integration_mcp_server._get_rest_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_response
            mock_get_client.return_value = mock_client
            
            # Test the tool
            input_data = ImportBulkDataInput(
                file_path=temp_test_file,
                content_type="text/csv",
                job_name="oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss",
                parameters=["204", "LEGACY", "2020-04-25", "#NULL", "#NULL", "#NULL", "1008", "1008"]
            )
            
            result = await import_bulk_data(input_data, mock_context)
            
            # Verify the result matches expected schema
            assert result.document_id == 98765
            assert result.file_name == "bulk_data.csv"
            assert result.request_id == 456789
            
            # Verify the REST client was called correctly
            mock_client.post.assert_called_once()
            call_args = mock_client.post.call_args[0][0]
            
            # Verify the payload structure for importBulkData
            assert call_args["OperationName"] == "importBulkData"
            assert "DocumentContent" in call_args
            assert call_args["ContentType"] == "text/csv"
            assert call_args["JobName"] == "oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss"
            assert call_args["ParameterList"] == "204,LEGACY,2020-04-25,#NULL,#NULL,#NULL,1008,1008"
            
            # Verify Base64 encoding was applied to file content
            assert isinstance(call_args["DocumentContent"], str)
            decoded_content = base64.b64decode(call_args["DocumentContent"]).decode('utf-8')
            assert "Name,Amount,Date" in decoded_content
    
    @pytest.mark.asyncio
    async def test_import_bulk_data_missing_document_id(self, mock_context, temp_test_file):
        """Test import_bulk_data tool with missing document ID in response."""
        # Mock response without DocumentId
        mock_response = {
            "OperationName": "importBulkData",
            "FileName": "bulk_data.csv",
            "ReqstId": "456789"
        }
        
        with patch('erp_integration_mcp_server._get_rest_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_response
            mock_get_client.return_value = mock_client
            
            input_data = ImportBulkDataInput(
                file_path=temp_test_file,
                content_type="text/csv",
                job_name="oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss",
                parameters=["204", "LEGACY"]
            )
            
            with pytest.raises(ERPError, match="Import bulk data failed: no document ID returned"):
                await import_bulk_data(input_data, mock_context)
    
    @pytest.mark.asyncio
    async def test_import_bulk_data_missing_request_id(self, mock_context, temp_test_file):
        """Test import_bulk_data tool with missing request ID in response."""
        # Mock response without ReqstId
        mock_response = {
            "OperationName": "importBulkData",
            "DocumentId": 98765,
            "FileName": "bulk_data.csv"
        }
        
        with patch('erp_integration_mcp_server._get_rest_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_response
            mock_get_client.return_value = mock_client
            
            input_data = ImportBulkDataInput(
                file_path=temp_test_file,
                content_type="text/csv",
                job_name="oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss",
                parameters=["204", "LEGACY"]
            )
            
            with pytest.raises(ERPError, match="Import bulk data failed: no request ID returned"):
                await import_bulk_data(input_data, mock_context)
    
    @pytest.mark.asyncio
    async def test_import_bulk_data_invalid_request_id_format(self, mock_context, temp_test_file):
        """Test import_bulk_data tool with invalid request ID format in response."""
        # Mock response with non-numeric ReqstId
        mock_response = {
            "OperationName": "importBulkData",
            "DocumentId": 98765,
            "FileName": "bulk_data.csv",
            "ReqstId": "invalid-id"
        }
        
        with patch('erp_integration_mcp_server._get_rest_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_response
            mock_get_client.return_value = mock_client
            
            input_data = ImportBulkDataInput(
                file_path=temp_test_file,
                content_type="text/csv",
                job_name="oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss",
                parameters=["204", "LEGACY"]
            )
            
            with pytest.raises(ERPError, match="Unexpected importBulkData response request ID"):
                await import_bulk_data(input_data, mock_context)
    
    @pytest.mark.asyncio
    async def test_import_bulk_data_file_not_found(self, mock_context):
        """Test import_bulk_data tool with non-existent file."""
        input_data = ImportBulkDataInput(
            file_path="/nonexistent/file.csv",
            content_type="text/csv",
            job_name="oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss",
            parameters=["204", "LEGACY"]
        )
        
        with pytest.raises(ERPError, match="File not found: /nonexistent/file.csv"):
            await import_bulk_data(input_data, mock_context)
    
    def test_import_bulk_data_request_model_validation(self):
        """Test ImportBulkDataRequest model validation and field mapping."""
        # Test with all required fields
        request = ImportBulkDataRequest(
            document_content="dGVzdCBjb250ZW50",  # Base64 for "test content"
            content_type="application/zip",
            file_name="bulk_import.zip",
            job_name="oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss",
            parameter_list="204,LEGACY,2020-04-25,#NULL,#NULL,#NULL,1008,1008"
        )
        
        # Test serialization with aliases
        data = request.model_dump(by_alias=True)
        assert data["OperationName"] == "importBulkData"
        assert data["DocumentContent"] == "dGVzdCBjb250ZW50"
        assert data["ContentType"] == "application/zip"
        assert data["FileName"] == "bulk_import.zip"
        assert data["JobName"] == "oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss"
        assert data["ParameterList"] == "204,LEGACY,2020-04-25,#NULL,#NULL,#NULL,1008,1008"
        
        # Test that operation name is automatically set
        assert request.operation_name == "importBulkData"
    
    def test_import_bulk_data_response_model_parsing(self):
        """Test ImportBulkDataResponse model parsing from Oracle API response."""
        # Test complete response
        response_data = {
            "OperationName": "importBulkData",
            "DocumentId": 98765,
            "FileName": "bulk_import.zip",
            "ReqstId": "456789",
            "RequestStatus": "SUBMITTED"
        }
        
        response = ImportBulkDataResponse(**response_data)
        assert response.operation_name == "importBulkData"
        assert response.document_id == 98765
        assert response.file_name == "bulk_import.zip"
        assert response.request_id == "456789"
        assert response.request_status == "SUBMITTED"
        
        # Test response with minimal fields
        minimal_response_data = {
            "OperationName": "importBulkData",
            "FileName": "minimal.csv"
        }
        
        minimal_response = ImportBulkDataResponse(**minimal_response_data)
        assert minimal_response.operation_name == "importBulkData"
        assert minimal_response.file_name == "minimal.csv"
        assert minimal_response.document_id is None
        assert minimal_response.request_id is None
        assert minimal_response.request_status is None
    
    @pytest.mark.asyncio
    async def test_import_bulk_data_with_binary_file(self, mock_context):
        """Test import_bulk_data with binary file content (ZIP file)."""
        # Create a temporary binary file (simulating ZIP content)
        with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as f:
            # Write some binary content that looks like a ZIP file
            zip_header = b'\x50\x4b\x03\x04\x14\x00\x00\x00\x08\x00'
            f.write(zip_header)
            f.write(b'test binary content for zip file')
            temp_zip_path = f.name
        
        try:
            # Mock the REST client and response
            mock_response = {
                "OperationName": "importBulkData",
                "DocumentId": 11111,
                "FileName": "test.zip",
                "ReqstId": "999888",
                "RequestStatus": "SUBMITTED"
            }
            
            with patch('erp_integration_mcp_server._get_rest_client') as mock_get_client:
                mock_client = AsyncMock()
                mock_client.post.return_value = mock_response
                mock_get_client.return_value = mock_client
                
                # Test the tool with binary file
                input_data = ImportBulkDataInput(
                    file_path=temp_zip_path,
                    content_type="application/zip",
                    job_name="oracle/apps/ess/financials/receivables/transactions/autoInvoices,AutoInvoiceImportEss",
                    parameters=["204", "LEGACY", "2020-04-25"]
                )
                
                result = await import_bulk_data(input_data, mock_context)
                
                # Verify the result
                assert result.document_id == 11111
                assert result.file_name == "test.zip"
                assert result.request_id == 999888
                
                # Verify the REST client was called correctly
                mock_client.post.assert_called_once()
                call_args = mock_client.post.call_args[0][0]
                
                # Verify Base64 encoding was applied to binary content
                assert "DocumentContent" in call_args
                assert isinstance(call_args["DocumentContent"], str)
                
                # Verify we can decode the Base64 content back to original binary
                decoded_content = base64.b64decode(call_args["DocumentContent"])
                assert decoded_content.startswith(zip_header)
                
        finally:
            # Cleanup
            if os.path.exists(temp_zip_path):
                os.unlink(temp_zip_path)
    
    @pytest.mark.asyncio
    async def test_import_bulk_data_parameter_formatting(self, mock_context, temp_test_file):
        """Test parameter list formatting in importBulkData operation."""
        # Mock the REST client and response
        mock_response = {
            "OperationName": "importBulkData",
            "DocumentId": 55555,
            "FileName": "params_test.csv",
            "ReqstId": "777666"
        }
        
        with patch('erp_integration_mcp_server._get_rest_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.post.return_value = mock_response
            mock_get_client.return_value = mock_client
            
            # Test with various parameter formats
            test_cases = [
                # Empty parameters
                ([], ""),
                # Single parameter
                (["SINGLE"], "SINGLE"),
                # Multiple parameters with special values
                (["204", "LEGACY", "2020-04-25", "#NULL", "#NULL", "#NULL", "1008", "1008"], 
                 "204,LEGACY,2020-04-25,#NULL,#NULL,#NULL,1008,1008"),
                # Parameters with spaces and special characters
                (["Value With Spaces", "Special@Chars", "123.45"], 
                 "Value With Spaces,Special@Chars,123.45")
            ]
            
            for parameters, expected_formatted in test_cases:
                input_data = ImportBulkDataInput(
                    file_path=temp_test_file,
                    content_type="text/csv",
                    job_name="oracle/apps/ess/test,TestJob",
                    parameters=parameters
                )
                
                await import_bulk_data(input_data, mock_context)
                
                # Verify parameter formatting
                call_args = mock_client.post.call_args[0][0]
                assert call_args["ParameterList"] == expected_formatted


class TestWaitForESSTerminalWithImportBulkData:
    """Test wait_for_ess_terminal tool with importBulkData workflow."""
    
    @pytest.mark.asyncio
    async def test_wait_for_terminal_after_import_bulk_data(self, mock_context):
        """Test complete workflow: importBulkData followed by wait_for_ess_terminal."""
        # Mock responses for status polling
        status_responses = [
            # First poll: job is running
            {
                "items": [{
                    "ReqstId": "123456",
                    "Status": "RUNNING",
                    "PercentComplete": 25
                }]
            },
            # Second poll: job is still running
            {
                "items": [{
                    "ReqstId": "123456",
                    "Status": "RUNNING", 
                    "PercentComplete": 75
                }]
            },
            # Third poll: job succeeded
            {
                "items": [{
                    "ReqstId": "123456",
                    "Status": "SUCCEEDED",
                    "PercentComplete": 100
                }]
            }
        ]
        
        with patch('erp_integration_mcp_server._get_rest_client') as mock_get_client:
            mock_client = AsyncMock()
            
            # Mock the get_with_finder method to return different responses on each call
            mock_client.get_with_finder.side_effect = status_responses
            mock_get_client.return_value = mock_client
            
            # Test wait_for_ess_terminal with a request ID from importBulkData
            input_data = WaitForESSInput(
                request_id=123456,
                poll_seconds=2,  # Short polling interval for testing
                timeout_seconds=30
            )
            
            # Mock asyncio.sleep to speed up the test
            with patch('asyncio.sleep', new_callable=AsyncMock):
                result = await wait_for_ess_terminal(input_data, mock_context)
            
            # Verify the final result
            assert result.status == "SUCCEEDED"
            assert result.percent_complete == 100
            
            # Verify that get_with_finder was called multiple times for polling
            assert mock_client.get_with_finder.call_count == 3
            
            # Verify all calls were for the correct finder and request ID
            for call in mock_client.get_with_finder.call_args_list:
                args, kwargs = call
                assert args[0] == "ESSJobStatusRF"
                assert kwargs["requestId"] == 123456
    
    @pytest.mark.asyncio
    async def test_wait_for_terminal_timeout(self, mock_context):
        """Test wait_for_ess_terminal timeout behavior."""
        # Mock response that never reaches terminal state
        running_response = {
            "items": [{
                "ReqstId": "123456",
                "Status": "RUNNING",
                "PercentComplete": 50
            }]
        }
        
        with patch('erp_integration_mcp_server._get_rest_client') as mock_get_client:
            mock_client = AsyncMock()
            mock_client.get_with_finder.return_value = running_response
            mock_get_client.return_value = mock_client
            
            input_data = WaitForESSInput(
                request_id=123456,
                poll_seconds=2,  # Minimum allowed value
                timeout_seconds=30  # Minimum allowed value
            )
            
            # Mock the event loop time to simulate timeout
            with patch('asyncio.get_event_loop') as mock_loop:
                mock_loop_instance = MagicMock()
                # First call returns 0, subsequent calls return values that exceed timeout
                mock_loop_instance.time.side_effect = [0, 0, 0, 35]  # Exceeds 30 second timeout
                mock_loop.return_value = mock_loop_instance
                
                # Mock asyncio.sleep to speed up the test
                with patch('asyncio.sleep', new_callable=AsyncMock):
                    with pytest.raises(ERPError, match="Timed out waiting for ESS request 123456"):
                        await wait_for_ess_terminal(input_data, mock_context)


class TestConfigurationValidation:
    """Test configuration validation for REST client factory."""
    
    def test_get_rest_client_missing_config(self):
        """Test _get_rest_client with missing configuration."""
        # Clear the cache first
        _get_rest_client.cache_clear()
        
        # Test with missing ERP_BASE_URL
        with patch('erp_integration_mcp_server.ERP_BASE_URL', ""):
            with patch('erp_integration_mcp_server.ERP_USERNAME', "user"):
                with patch('erp_integration_mcp_server.ERP_PASSWORD', "pass"):
                    with pytest.raises(ERPError, match="Missing required configuration: ERP_BASE_URL"):
                        _get_rest_client()
        
        # Clear cache between tests
        _get_rest_client.cache_clear()
        
        # Test with missing ERP_USERNAME
        with patch('erp_integration_mcp_server.ERP_BASE_URL', "https://test.com"):
            with patch('erp_integration_mcp_server.ERP_USERNAME', ""):
                with patch('erp_integration_mcp_server.ERP_PASSWORD', "pass"):
                    with pytest.raises(ERPError, match="Missing required configuration: ERP_USERNAME"):
                        _get_rest_client()
        
        # Clear cache between tests
        _get_rest_client.cache_clear()
        
        # Test with missing ERP_PASSWORD
        with patch('erp_integration_mcp_server.ERP_BASE_URL', "https://test.com"):
            with patch('erp_integration_mcp_server.ERP_USERNAME', "user"):
                with patch('erp_integration_mcp_server.ERP_PASSWORD', ""):
                    with pytest.raises(ERPError, match="Missing required configuration: ERP_PASSWORD"):
                        _get_rest_client()
    
    def test_get_rest_client_invalid_base_url(self):
        """Test _get_rest_client with invalid base URL format."""
        # Clear the cache first
        _get_rest_client.cache_clear()
        
        with patch('erp_integration_mcp_server.ERP_BASE_URL', "invalid-url"):
            with patch('erp_integration_mcp_server.ERP_USERNAME', "user"):
                with patch('erp_integration_mcp_server.ERP_PASSWORD', "pass"):
                    with pytest.raises(ERPError, match="Invalid ERP_BASE_URL format"):
                        _get_rest_client()
    
    def test_get_rest_client_success(self):
        """Test successful _get_rest_client creation."""
        # Clear the cache first
        _get_rest_client.cache_clear()
        
        with patch('erp_integration_mcp_server.ERP_BASE_URL', "https://test.oraclecloud.com"):
            with patch('erp_integration_mcp_server.ERP_USERNAME', "testuser"):
                with patch('erp_integration_mcp_server.ERP_PASSWORD', "testpass"):
                    with patch('erp_integration_mcp_server.VERIFY_SSL', True):
                        client = _get_rest_client()
                        assert isinstance(client, ERPRestClient)
                        assert client.base_url == "https://test.oraclecloud.com"
                        assert client.username == "testuser"