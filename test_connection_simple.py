#!/usr/bin/env python3
"""Simple test script to verify Odoo connection works."""

import asyncio
import os
import aiohttp
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_odoo_connection():
    """Test basic Odoo connection and authentication."""
    url = os.getenv("TEST_ODOO_URL", "https://source2.odoo.com")
    db = os.getenv("TEST_ODOO_DATABASE", "source2")
    username = os.getenv("TEST_ODOO_USERNAME")
    password = os.getenv("TEST_ODOO_PASSWORD")
    
    print(f"Testing connection to {url}")
    print(f"Database: {db}")
    print(f"Username: {username}")
    
    # Create session with proper configuration
    connector = aiohttp.TCPConnector(limit=10, force_close=True)
    timeout = aiohttp.ClientTimeout(total=30)
    
    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        # Test authentication
        auth_url = f"{url}/jsonrpc"
        payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": "common",
                "method": "authenticate",
                "args": [db, username, password, {}],
            },
            "id": 1,
        }
        
        print("\nAuthenticating...")
        async with session.post(auth_url, json=payload) as resp:
            result = await resp.json()
            if "error" in result:
                print(f"Authentication failed: {result['error']}")
                return False
            
            uid = result.get("result")
            if not uid:
                print("Authentication failed: No UID returned")
                return False
                
            print(f"✓ Authentication successful! UID: {uid}")
            
        # Test basic API call - get server version
        version_payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": "common",
                "method": "version",
                "args": [],
            },
            "id": 2,
        }
        
        print("\nGetting server version...")
        async with session.post(auth_url, json=version_payload) as resp:
            result = await resp.json()
            if "error" in result:
                print(f"Version call failed: {result['error']}")
                return False
                
            version = result.get("result", {})
            print(f"✓ Server version: {version.get('server_version', 'Unknown')}")
            print(f"  Protocol version: {version.get('protocol_version', 'Unknown')}")
            
        # Test object API - search for users
        object_payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": "object",
                "method": "execute_kw",
                "args": [
                    db,
                    uid,
                    password,
                    "res.users",
                    "search_count",
                    [[]],
                    {}
                ],
            },
            "id": 3,
        }
        
        print("\nCounting users...")
        async with session.post(auth_url, json=object_payload) as resp:
            result = await resp.json()
            if "error" in result:
                print(f"User count failed: {result['error']}")
                return False
                
            user_count = result.get("result", 0)
            print(f"✓ Total users in system: {user_count}")
            
    print("\n✅ All tests passed! Odoo connection is working properly.")
    return True

if __name__ == "__main__":
    # Run the async test
    success = asyncio.run(test_odoo_connection())
    exit(0 if success else 1)