"""
Simple test for file upload without optional fields that might cause validation errors.
"""
import asyncio
import os
import tempfile
from dotenv import load_dotenv

load_dotenv()

from erp_integration_mcp_server import (
    upload_file_to_ucm,
    UploadToUCMInput,
    _get_rest_client
)


class MockContext:
    pass


async def test_simple_upload():
    """Test uploading a file with minimal required fields only."""
    print("Testing simple file upload (minimal fields)...")
    
    # Clear cache for fresh client
    _get_rest_client.cache_clear()
    
    # Create a small test CSV file
    test_content = "Name,Amount\nTest User,100.50\n"
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
        f.write(test_content)
        temp_path = f.name
    
    try:
        mock_ctx = MockContext()
        
        # Use minimal required fields only
        input_data = UploadToUCMInput(
            file_path=temp_path,
            content_type="text/csv",
            document_account="fin$/receivables$/import$"
            # Removed optional fields: document_title, document_author
        )
        
        result = await upload_file_to_ucm(input_data, mock_ctx)
        print(f"✅ Simple upload successful:")
        print(f"   Document ID: {result.document_id}")
        print(f"   File Name: {result.file_name}")
        return True
        
    except Exception as e:
        print(f"❌ Simple upload failed: {e}")
        return False
        
    finally:
        # Cleanup temp file
        if os.path.exists(temp_path):
            os.unlink(temp_path)


if __name__ == "__main__":
    asyncio.run(test_simple_upload())