#!/usr/bin/env python
"""Test the MCP prompts functionality."""

import asyncio
import os

import aiohttp
from dotenv import load_dotenv
from odoo_mcp.connection import OdooAsyncClient, OdooConnectionConfig

# Load environment variables
load_dotenv()


async def test_prompts():
    """Test prompt-like functionality using the Odoo client directly."""
    print("Testing Odoo MCP Prompt Functionality...\n")

    # Create config
    config = OdooConnectionConfig(
        url=os.getenv("ODOO_URL"),
        database=os.getenv("ODOO_DATABASE"),
        username=os.getenv("ODOO_USERNAME"),
        password=os.getenv("ODOO_PASSWORD"),
    )

    # Create session and client
    session = aiohttp.ClientSession()
    client = OdooAsyncClient(session=session, config=config)

    try:
        # Authenticate
        print("Authenticating with Odoo...")
        await client.authenticate()
        print("✅ Authentication successful\n")

        # Test 1: Partner Analysis
        print("=" * 50)
        print("Test 1: Partner Analysis")
        print("=" * 50)

        # Get recent partners
        partners = await client.execute_kw(
            "res.partner",
            "search_read",
            [[]],
            {
                "fields": ["name", "email", "phone", "is_company"],
                "limit": 10,
                "order": "create_date desc",
            },
        )

        print(f"Found {len(partners)} partners")
        if partners:
            companies = [p for p in partners if p.get("is_company")]
            contacts = [p for p in partners if not p.get("is_company")]
            print(f"\nCompanies: {len(companies)}, Contacts: {len(contacts)}")
            print("\nRecent Partners:")
            for p in partners[:5]:
                partner_type = "Company" if p.get("is_company") else "Contact"
                print(f"- {p['name']} ({partner_type}) - {p.get('email', 'No email')}")
        print()

        # Test 2: Available Models
        print("=" * 50)
        print("Test 2: Available Models")
        print("=" * 50)

        # Get available models
        models = await client.execute_kw(
            "ir.model",
            "search_read",
            [
                [
                    [
                        "model",
                        "in",
                        [
                            "res.partner",
                            "res.users",
                            "res.company",
                            "sale.order",
                            "product.product",
                        ],
                    ]
                ]
            ],
            {"fields": ["name", "model"], "limit": 10},
        )

        print("Checking common models:")
        for m in models:
            print(f"- {m['model']}: {m['name']}")
        print()

        # Test 3: Partner Count
        print("=" * 50)
        print("Test 3: Customer Analysis")
        print("=" * 50)

        # Count partners
        partner_count = await client.execute_kw(
            "res.partner", "search_count", [[["is_company", "=", True]]]
        )

        print(f"Total companies: {partner_count}")

        # Get recent partners
        partners = await client.execute_kw(
            "res.partner",
            "search_read",
            [[["is_company", "=", True]]],
            {
                "fields": ["name", "email", "phone"],
                "limit": 5,
                "order": "create_date desc",
            },
        )

        if partners:
            print("\nRecent Companies:")
            for p in partners:
                print(f"- {p['name']} ({p.get('email', 'No email')})")

        print("\n✅ All tests completed successfully!")

    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback

        traceback.print_exc()

    finally:
        await session.close()


if __name__ == "__main__":
    asyncio.run(test_prompts())
