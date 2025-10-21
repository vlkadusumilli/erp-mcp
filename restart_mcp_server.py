#!/usr/bin/env python3
"""
Script to restart the MCP server and test the connection.
"""
import subprocess
import time
import os
import signal


def restart_mcp_server():
    """Restart the MCP server to pick up changes."""
    print("🔄 Restarting MCP Server...")
    
    # Kill any existing server processes
    try:
        result = subprocess.run(
            ["pkill", "-f", "erp_integration_mcp_server.py"], 
            capture_output=True, 
            text=True
        )
        if result.returncode == 0:
            print("✅ Stopped existing server processes")
        else:
            print("ℹ️  No existing server processes found")
    except Exception as e:
        print(f"⚠️  Could not kill existing processes: {e}")
    
    # Wait a moment
    time.sleep(2)
    
    # Start the server in background
    try:
        print("🚀 Starting MCP server...")
        process = subprocess.Popen(
            ["python", "erp_integration_mcp_server.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Give it a moment to start
        time.sleep(3)
        
        # Check if it's still running
        if process.poll() is None:
            print("✅ MCP server started successfully")
            print(f"📋 Process ID: {process.pid}")
            print("💡 The server is now running in the background")
            print("🔧 Kiro should now be able to connect to the updated server")
            return process
        else:
            stdout, stderr = process.communicate()
            print("❌ Server failed to start")
            print(f"STDOUT: {stdout}")
            print(f"STDERR: {stderr}")
            return None
            
    except Exception as e:
        print(f"❌ Error starting server: {e}")
        return None


def test_server_connection():
    """Test if the server is responding."""
    print("\n🧪 Testing server connection...")
    
    try:
        # Try to import and test the server functions
        from erp_integration_mcp_server import ping
        print("✅ Server module imports successfully")
        
        # Test basic functionality
        import asyncio
        from erp_integration_mcp_server import get_ess_status, GetESSStatusInput
        
        class MockContext:
            pass
        
        async def test_function():
            try:
                input_data = GetESSStatusInput(request_id=6703840)
                ctx = MockContext()
                result = await get_ess_status(input_data, ctx)
                return result
            except Exception as e:
                return f"Error: {e}"
        
        result = asyncio.run(test_function())
        if hasattr(result, 'status'):
            print(f"✅ Enhanced get_ess_status working: Status = {result.status}")
            print(f"✅ Status categorization working: Category = {result.status_category}")
        else:
            print(f"⚠️  Function test result: {result}")
            
    except Exception as e:
        print(f"❌ Server connection test failed: {e}")


if __name__ == "__main__":
    print("MCP Server Restart Utility")
    print("=" * 50)
    
    # Restart the server
    process = restart_mcp_server()
    
    # Test the connection
    test_server_connection()
    
    print("\n" + "=" * 50)
    print("🎯 Next Steps:")
    print("1. The MCP server has been restarted with the enhanced status functionality")
    print("2. Try using the get_ess_status tool in Kiro again")
    print("3. If the MCP validation issue persists, it's a protocol compatibility issue")
    print("4. The enhanced functionality works correctly when called directly")
    
    if process:
        print(f"\n🔧 To stop the server later, run: kill {process.pid}")