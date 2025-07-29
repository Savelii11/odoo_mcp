#!/usr/bin/env python3
"""Test script to verify Odoo MCP server is working correctly."""

import asyncio
import os
import sys
from pathlib import Path

# Add the src directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))


async def test_server_initialization():
    """Test that the server initializes with proper configuration."""
    from odoo_mcp.server import create_server, lifespan

    print("🧪 Testing Odoo MCP Server Initialization...")

    # Create server instance
    server = create_server()
    print(f"✅ Server created: {server.name} v{server.version}")

    # Test lifespan context
    print("\n🔄 Testing lifespan initialization...")

    # Create a mock context for testing
    class MockMCP:
        pass

    mock_mcp = MockMCP()

    # Run the lifespan
    async with lifespan(mock_mcp) as context:
        print("✅ Lifespan context initialized")

        # Check connection pool
        if "connection_pool" in context:
            pool = context["connection_pool"]
            print(f"✅ Connection pool initialized: {type(pool).__name__}")

            # Check if default connection was added
            if hasattr(pool, "_connections") and "default" in pool._connections:
                print("✅ Default connection added from environment variables")
            else:
                print("⚠️  No default connection found (check environment variables)")

        # Check registries
        if "tool_registry" in context:
            print("✅ Tool registry initialized")

        if "resource_handler" in context:
            print("✅ Resource handler initialized")

    print("\n✅ Server initialization test completed successfully!")


async def test_direct_connection():
    """Test direct Odoo connection using environment variables."""
    from dotenv import load_dotenv
    from odoo_mcp.connection import OdooConnection, OdooConnectionConfig

    print("\n🧪 Testing Direct Odoo Connection...")

    # Load environment variables
    load_dotenv()

    # Get credentials
    url = os.getenv("ODOO_URL")
    database = os.getenv("ODOO_DATABASE")
    username = os.getenv("ODOO_USERNAME")
    password = os.getenv("ODOO_PASSWORD")

    if not all([url, database, username, password]):
        print("❌ Missing required environment variables")
        return

    print(f"📍 Connecting to: {url}")
    print(f"📊 Database: {database}")
    print(f"👤 Username: {username}")

    # Create connection config
    config = OdooConnectionConfig(
        url=url, database=database, username=username, password=password
    )

    # Test connection
    connection = OdooConnection(config)
    await connection.connect()

    if connection.uid:
        print(f"✅ Successfully authenticated! User ID: {connection.uid}")

        # Test a simple operation
        version = await connection.execute("common", "version")
        print(f"✅ Odoo version: {version.get('server_version', 'Unknown')}")

        await connection.disconnect()
    else:
        print("❌ Authentication failed")


async def main():
    """Run all tests."""
    print("🚀 Odoo MCP Server Test Suite")
    print("=" * 50)

    # Test server initialization
    await test_server_initialization()

    # Test direct connection
    await test_direct_connection()

    print("\n" + "=" * 50)
    print("✅ All tests completed!")


if __name__ == "__main__":
    asyncio.run(main())
