#!/usr/bin/env python3
"""
Direct test of Odoo connection without MCP
Tests the actual Odoo API connection and operations
"""

import asyncio
import os
import xmlrpc.client
from datetime import datetime

import aiohttp
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


async def test_odoo_direct():
    """Test Odoo connection and operations directly"""

    # Get credentials from environment
    url = os.getenv("ODOO_URL")
    database = os.getenv("ODOO_DATABASE")
    username = os.getenv("ODOO_USERNAME")
    password = os.getenv("ODOO_PASSWORD")

    print("🧪 ODOO DIRECT CONNECTION TEST")
    print("=" * 50)
    print(f"URL: {url}")
    print(f"Database: {database}")
    print(f"Username: {username}")
    print(f"Password: {'*' * len(password) if password else 'NOT SET'}")
    print("=" * 50)

    if not all([url, database, username, password]):
        print("❌ Missing required environment variables!")
        return

    # Create session
    connector = aiohttp.TCPConnector(limit=10, force_close=True)
    timeout = aiohttp.ClientTimeout(total=30)

    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        # Test 1: Authentication
        print("\n📋 Test 1: Authentication")
        try:
            auth_endpoint = f"{url}/xmlrpc/2/common"

            # Build XML-RPC request
            params = xmlrpc.client.dumps(
                (database, username, password, {}), "authenticate"
            )

            async with session.post(
                auth_endpoint, data=params, headers={"Content-Type": "text/xml"}
            ) as response:
                response_data = await response.read()
                result, method_name = xmlrpc.client.loads(response_data)

                if result and result[0]:
                    uid = int(result[0])
                    print(f"✅ Authentication successful! UID: {uid}")
                else:
                    print("❌ Authentication failed!")
                    return
        except Exception as e:
            print(f"❌ Authentication error: {e}")
            return

        # Helper function for execute_kw
        async def execute_kw(model, method, args, kwargs=None):
            """Execute method on Odoo model"""
            endpoint = f"{url}/xmlrpc/2/object"
            params = xmlrpc.client.dumps(
                (database, uid, password, model, method, args, kwargs or {}),
                "execute_kw",
            )

            async with session.post(
                endpoint, data=params, headers={"Content-Type": "text/xml"}
            ) as response:
                response_data = await response.read()
                result, method_name = xmlrpc.client.loads(response_data)
                return result[0] if result else None

        # Test 2: Search Partners
        print("\n📋 Test 2: Search Partners")
        try:
            partner_ids = await execute_kw(
                "res.partner", "search", [[["is_company", "=", True]]], {"limit": 5}
            )
            print(f"✅ Found {len(partner_ids)} company partners: {partner_ids}")
        except Exception as e:
            print(f"❌ Search error: {e}")

        # Test 3: Read Partner Details
        print("\n📋 Test 3: Read Partner Details")
        try:
            if partner_ids:
                partners = await execute_kw(
                    "res.partner", "read", [partner_ids[:2], ["name", "email", "phone"]]
                )
                for partner in partners:
                    print(
                        f"✅ Partner: {partner['name']} - {partner.get('email', 'N/A')}"
                    )
        except Exception as e:
            print(f"❌ Read error: {e}")

        # Test 4: Create Test Partner
        print("\n📋 Test 4: Create Test Partner")
        try:
            test_partner_data = {
                "name": f"MCP Test Partner {datetime.now().strftime('%Y%m%d_%H%M%S')}",
                "email": "test@mcp-odoo.com",
                "phone": "+1234567890",
                "is_company": True,
                "comment": "Created by Odoo MCP test",
            }

            partner_id = await execute_kw("res.partner", "create", [test_partner_data])
            print(f"✅ Created partner ID: {partner_id}")

            # Test 5: Update Partner
            print("\n📋 Test 5: Update Partner")
            try:
                success = await execute_kw(
                    "res.partner", "write", [[partner_id], {"phone": "+9876543210"}]
                )
                print(f"✅ Updated partner: {success}")
            except Exception as e:
                print(f"❌ Update error: {e}")

            # Test 6: Delete Partner
            print("\n📋 Test 6: Delete Test Partner")
            try:
                success = await execute_kw("res.partner", "unlink", [[partner_id]])
                print(f"✅ Deleted partner: {success}")
            except Exception as e:
                print(f"❌ Delete error: {e}")

        except Exception as e:
            print(f"❌ Create error: {e}")

        # Test 7: Get Model Fields
        print("\n📋 Test 7: Get Model Fields")
        try:
            fields = await execute_kw(
                "res.partner",
                "fields_get",
                [],
                {"attributes": ["string", "type", "required"]},
            )
            print(f"✅ Retrieved {len(fields)} fields")
            # Show first 3 fields
            for i, (field_name, field_info) in enumerate(list(fields.items())[:3]):
                print(
                    f"   - {field_name}: {field_info.get('string')} ({field_info.get('type')})"
                )
        except Exception as e:
            print(f"❌ Fields get error: {e}")

        # Test 8: Search Count
        print("\n📋 Test 8: Search Count")
        try:
            count = await execute_kw(
                "res.partner", "search_count", [[["is_company", "=", True]]]
            )
            print(f"✅ Total company partners: {count}")
        except Exception as e:
            print(f"❌ Search count error: {e}")

    print("\n" + "=" * 50)
    print("✅ ODOO DIRECT TEST COMPLETED")
    print("=" * 50)


if __name__ == "__main__":
    print("🚀 Starting Odoo Direct Connection Test...")
    asyncio.run(test_odoo_direct())
