#!/usr/bin/env python3
"""Demo script to show Odoo operations through the MCP server."""

import asyncio
import os
from datetime import datetime
import aiohttp
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def demo_odoo_operations():
    """Demonstrate various Odoo operations."""
    url = os.getenv("ODOO_URL", "https://source2.odoo.com")
    db = os.getenv("ODOO_DATABASE", "source2")
    username = os.getenv("ODOO_USERNAME")
    password = os.getenv("ODOO_PASSWORD")

    print(f"🔗 Connecting to Odoo at {url}")
    print(f"📊 Database: {db}")
    print(f"👤 User: {username}\n")

    # Create session
    connector = aiohttp.TCPConnector(limit=10, force_close=True)
    timeout = aiohttp.ClientTimeout(total=30)

    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        # Authenticate
        auth_url = f"{url}/jsonrpc"
        auth_payload = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": {
                "service": "common",
                "method": "authenticate",
                "args": [db, username, password, {}],
            },
            "id": 1,
        }

        print("🔐 Authenticating...")
        async with session.post(auth_url, json=auth_payload) as resp:
            result = await resp.json()
            uid = result.get("result")
            print(f"✅ Authenticated! UID: {uid}\n")

        # Helper function for API calls
        async def execute_kw(model, method, args, kwargs=None):
            payload = {
                "jsonrpc": "2.0",
                "method": "call",
                "params": {
                    "service": "object",
                    "method": "execute_kw",
                    "args": [db, uid, password, model, method, args, kwargs or {}],
                },
                "id": 2,
            }
            async with session.post(auth_url, json=payload) as resp:
                result = await resp.json()
                return result.get("result")

        # 1. CREATE TEST PARTNERS
        print("📝 Creating test partners...")
        partner_ids = []

        partners_data = [
            {
                "name": f"MCP Test Partner {datetime.now().strftime('%Y%m%d_%H%M%S')}_1",
                "email": "test1@mcp-odoo.com",
                "phone": "+1234567890",
                "is_company": True,
                "street": "123 Test Street",
                "city": "Test City",
                "country_id": 233,  # United States
            },
            {
                "name": f"MCP Test Contact {datetime.now().strftime('%Y%m%d_%H%M%S')}_2",
                "email": "test2@mcp-odoo.com",
                "phone": "+0987654321",
                "is_company": False,
            }
        ]

        for partner_data in partners_data:
            partner_id = await execute_kw("res.partner", "create", [partner_data])
            partner_ids.append(partner_id)
            print(f"  ✅ Created partner: {partner_data['name']} (ID: {partner_id})")

        # 2. READ PARTNERS BACK
        print("\n🔍 Reading created partners...")
        partners = await execute_kw(
            "res.partner",
            "read",
            [partner_ids, ["name", "email", "phone", "is_company"]]
        )
        for partner in partners:
            print(f"  📋 {partner['name']} - {partner['email']} - Company: {partner['is_company']}")

        # 3. SEARCH FOR PARTNERS
        print("\n🔎 Searching for MCP test partners...")
        search_ids = await execute_kw(
            "res.partner",
            "search",
            [[["name", "ilike", "MCP Test"]]],
            {"limit": 10}
        )
        print(f"  Found {len(search_ids)} MCP test partners")

        # 4. UPDATE A PARTNER
        print("\n✏️ Updating partner...")
        await execute_kw(
            "res.partner",
            "write",
            [[partner_ids[0]], {"comment": "Updated via MCP demo script"}]
        )
        print(f"  ✅ Updated partner {partner_ids[0]} with comment")

        # 5. GET FIELD INFORMATION
        print("\n📊 Getting res.partner field information...")
        fields = await execute_kw(
            "res.partner",
            "fields_get",
            [],
            {"attributes": ["string", "type", "required"]}
        )
        print(f"  Total fields available: {len(fields)}")
        print("  Sample fields:")
        for field_name in list(fields.keys())[:5]:
            field = fields[field_name]
            print(f"    - {field_name}: {field['string']} (type: {field['type']})")

        # 6. COUNT RECORDS
        print("\n📈 Counting records in different models...")
        models = ["res.partner", "res.users", "res.company", "res.country"]
        for model in models:
            count = await execute_kw(model, "search_count", [[]])
            print(f"  {model}: {count} records")

        # 7. SHOW WHAT WE CREATED
        print("\n✨ Summary of created resources:")
        print("  - Partners created: 2")
        print("  - Partner IDs:", partner_ids)
        print("\n💡 These records will remain in Odoo for you to see!")
        print("  You can find them by searching for 'MCP Test' in the Contacts module.")

        return partner_ids

if __name__ == "__main__":
    # Run the demo
    created_ids = asyncio.run(demo_odoo_operations())
    print(f"\n🎉 Demo completed! Created records: {created_ids}")
