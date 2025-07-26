#!/usr/bin/env python3
"""Test MCP client to verify the server is working."""

import asyncio
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def test_mcp_server():
    """Test the MCP server functionality."""
    server_params = StdioServerParameters(
        command="uv",
        args=["run", "odoo-mcp-server"],
        env=None
    )
    
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize the session
            await session.initialize()
            
            # Get server information after initialization
            print(f"Connected to MCP server")
            
            # List available tools
            tools = await session.list_tools()
            print(f"\nAvailable tools: {len(tools.tools)}")
            for tool in tools.tools[:5]:  # Show first 5 tools
                print(f"  - {tool.name}: {tool.description}")
            
            # Test authentication by calling a simple tool
            print("\nTesting odoo_search_count tool...")
            result = await session.call_tool(
                "odoo_search_count",
                {
                    "instance_id": "default",
                    "model": "res.users",
                    "domain": []
                }
            )
            
            print(f"User count result: {result.content}")
            
            # List resources
            resources = await session.list_resources()
            print(f"\nAvailable resources: {len(resources.resources)}")
            for resource in resources.resources[:3]:
                print(f"  - {resource.uri}: {resource.name}")
    
    print("\n✅ MCP server test completed successfully!")


if __name__ == "__main__":
    asyncio.run(test_mcp_server())