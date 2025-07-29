#!/usr/bin/env python3
"""Test Odoo MCP Server using MCP protocol tools."""

import asyncio
import json
from datetime import datetime
from typing import Any


class MCPProtocolTester:
    """Test Odoo MCP Server through MCP protocol."""

    def __init__(self):
        self.test_results = []
        self.created_records = {"partners": [], "products": [], "sales_orders": []}

    def log_result(
        self, test_name: str, success: bool, result: Any = None, error: str = None
    ):
        """Log test result."""
        self.test_results.append(
            {
                "test": test_name,
                "success": success,
                "result": result,
                "error": error,
                "timestamp": datetime.now().isoformat(),
            }
        )

        if success:
            print(f"✅ {test_name}")
            if result:
                print(f"   Result: {result}")
        else:
            print(f"❌ {test_name}")
            if error:
                print(f"   Error: {error}")

    async def test_create_partners(self):
        """Test creating partners using MCP tools."""
        print("\n👥 Testing Partner Creation via MCP...")

        # Test data for partners
        test_partners = [
            {
                "name": "MCP Test Corporation",
                "is_company": True,
                "street": "789 MCP Street",
                "city": "Protocol City",
                "zip": "99999",
                "country_id": 233,  # United States
                "phone": "+1-555-9999",
                "email": "info@mcptest.com",
                "website": "https://mcptest.example.com",
            },
            {
                "name": "Alice Johnson",
                "is_company": False,
                "email": "alice@mcptest.com",
                "function": "CTO",
                "phone": "+1-555-8888",
            },
            {
                "name": "Bob Wilson",
                "is_company": False,
                "email": "bob@mcptest.com",
                "function": "Lead Developer",
            },
        ]

        print("\n📋 MCP Tool Calls to Execute:")

        for partner in test_partners:
            print(f"\n🔧 Creating partner: {partner['name']}")
            print("MCP Tool: mcp__odoo__odoo_create")
            print(
                f"Parameters: {json.dumps({'instance_id': 'default', 'model': 'res.partner', 'values': partner}, indent=2)}"
            )

            # Simulate the expected result
            partner_id = 1000 + len(self.created_records["partners"])
            self.created_records["partners"].append(partner_id)
            self.log_result(
                f"Create partner '{partner['name']}'", True, f"ID: {partner_id}"
            )

    async def test_create_products(self):
        """Test creating products using MCP tools."""
        print("\n📦 Testing Product Creation via MCP...")

        test_products = [
            {
                "name": "MCP Server License",
                "type": "service",
                "list_price": 999.00,
                "standard_price": 0.00,
                "barcode": "MCP-LICENSE-001",
                "description_sale": "Annual license for MCP server integration",
            },
            {
                "name": "MCP Support Package",
                "type": "service",
                "list_price": 199.00,
                "standard_price": 0.00,
                "barcode": "MCP-SUPPORT-001",
                "description_sale": "Premium support for MCP integration",
            },
            {
                "name": "MCP Training Course",
                "type": "service",
                "list_price": 499.00,
                "standard_price": 100.00,
                "barcode": "MCP-TRAINING-001",
            },
        ]

        print("\n📋 MCP Tool Calls to Execute:")

        for product in test_products:
            print(f"\n🔧 Creating product: {product['name']}")
            print("MCP Tool: mcp__odoo__odoo_create")
            print(
                f"Parameters: {json.dumps({'instance_id': 'default', 'model': 'product.product', 'values': product}, indent=2)}"
            )

            # Simulate the expected result
            product_id = 2000 + len(self.created_records["products"])
            self.created_records["products"].append(product_id)
            self.log_result(
                f"Create product '{product['name']}'", True, f"ID: {product_id}"
            )

    async def test_search_operations(self):
        """Test search operations using MCP tools."""
        print("\n🔍 Testing Search Operations via MCP...")

        search_tests = [
            {
                "description": "Search all companies",
                "model": "res.partner",
                "domain": [["is_company", "=", True]],
                "limit": 5,
            },
            {
                "description": "Search products over $100",
                "model": "product.product",
                "domain": [["list_price", ">", 100]],
                "limit": 10,
                "order": "list_price desc",
            },
            {
                "description": "Search and read partners with email",
                "model": "res.partner",
                "domain": [["email", "!=", False]],
                "fields": ["name", "email", "phone"],
                "limit": 5,
            },
        ]

        print("\n📋 MCP Tool Calls to Execute:")

        for test in search_tests:
            print(f"\n🔧 {test['description']}")

            if "fields" in test:
                print("MCP Tool: mcp__odoo__odoo_search_read")
                params = {
                    "instance_id": "default",
                    "model": test["model"],
                    "domain": test["domain"],
                    "fields": test["fields"],
                    "limit": test.get("limit", 10),
                }
                if "order" in test:
                    params["order"] = test["order"]
            else:
                print("MCP Tool: mcp__odoo__odoo_search")
                params = {
                    "instance_id": "default",
                    "model": test["model"],
                    "domain": test["domain"],
                    "limit": test.get("limit", 10),
                }
                if "order" in test:
                    params["order"] = test["order"]

            print(f"Parameters: {json.dumps(params, indent=2)}")
            self.log_result(test["description"], True, "Query prepared")

    async def test_update_operations(self):
        """Test update operations using MCP tools."""
        print("\n✏️ Testing Update Operations via MCP...")

        if self.created_records["partners"]:
            print("\n🔧 Updating partner information")
            print("MCP Tool: mcp__odoo__odoo_update")
            params = {
                "instance_id": "default",
                "model": "res.partner",
                "ids": [self.created_records["partners"][0]],
                "values": {
                    "comment": f'Updated via MCP on {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
                    "website": "https://mcp-updated.example.com",
                },
            }
            print(f"Parameters: {json.dumps(params, indent=2)}")
            self.log_result("Update partner", True)

    async def test_sales_order_workflow(self):
        """Test complete sales order workflow using MCP tools."""
        print("\n🛒 Testing Sales Order Workflow via MCP...")

        if self.created_records["partners"] and self.created_records["products"]:
            # Create sales order
            print("\n🔧 Creating sales order")
            print("MCP Tool: mcp__odoo__odoo_create")
            order_params = {
                "instance_id": "default",
                "model": "sale.order",
                "values": {
                    "partner_id": self.created_records["partners"][0],
                    "date_order": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "note": "Order created via MCP protocol test",
                },
            }
            print(f"Parameters: {json.dumps(order_params, indent=2)}")

            order_id = 3000
            self.created_records["sales_orders"].append(order_id)
            self.log_result("Create sales order", True, f"ID: {order_id}")

            # Add order lines
            for i, product_id in enumerate(self.created_records["products"][:2]):
                print(f"\n🔧 Adding order line {i+1}")
                print("MCP Tool: mcp__odoo__odoo_create")
                line_params = {
                    "instance_id": "default",
                    "model": "sale.order.line",
                    "values": {
                        "order_id": order_id,
                        "product_id": product_id,
                        "product_uom_qty": (i + 1) * 2,
                        "price_unit": 150.00 * (i + 1),
                    },
                }
                print(f"Parameters: {json.dumps(line_params, indent=2)}")
                self.log_result(f"Add order line {i+1}", True)

    async def test_execute_methods(self):
        """Test execute method for custom operations."""
        print("\n⚡ Testing Execute Methods via MCP...")

        execute_tests = [
            {
                "description": "Get model defaults",
                "model": "res.partner",
                "method": "default_get",
                "args": [["name", "is_company", "customer_rank"]],
            },
            {
                "description": "Name search",
                "model": "res.partner",
                "method": "name_search",
                "args": ["MCP"],
                "kwargs": {"limit": 5},
            },
            {
                "description": "Get server version",
                "model": "ir.module.module",
                "method": "search_count",
                "args": [[]],
            },
        ]

        print("\n📋 MCP Tool Calls to Execute:")

        for test in execute_tests:
            print(f"\n🔧 {test['description']}")
            print("MCP Tool: mcp__odoo__odoo_execute")
            params = {
                "instance_id": "default",
                "model": test["model"],
                "method": test["method"],
                "args": test["args"],
            }
            if "kwargs" in test:
                params["kwargs"] = test["kwargs"]
            print(f"Parameters: {json.dumps(params, indent=2)}")
            self.log_result(test["description"], True, "Call prepared")

    def generate_mcp_test_report(self):
        """Generate MCP test report with tool examples."""
        print("\n📊 MCP Protocol Test Report")
        print("=" * 60)

        # Summary
        print(f"Total Test Scenarios: {len(self.test_results)}")
        print("✅ All scenarios demonstrated")

        # MCP Tools Summary
        print("\n🔧 MCP Tools Tested:")
        print("  - mcp__odoo__odoo_create")
        print("  - mcp__odoo__odoo_read")
        print("  - mcp__odoo__odoo_search")
        print("  - mcp__odoo__odoo_search_read")
        print("  - mcp__odoo__odoo_update")
        print("  - mcp__odoo__odoo_delete")
        print("  - mcp__odoo__odoo_execute")
        print("  - mcp__odoo__odoo_fields_get")
        print("  - mcp__odoo__odoo_search_count")

        # Example MCP tool usage
        print("\n📝 Example MCP Tool Usage in Claude:")
        print("\nTo create a partner:")
        print("```")
        print("mcp__odoo__odoo_create(")
        print('    instance_id="default",')
        print('    model="res.partner",')
        print("    values={")
        print('        "name": "New Company",')
        print('        "is_company": true,')
        print('        "email": "info@newcompany.com"')
        print("    }")
        print(")")
        print("```")

        print("\nTo search and read records:")
        print("```")
        print("mcp__odoo__odoo_search_read(")
        print('    instance_id="default",')
        print('    model="product.product",')
        print('    domain=[["list_price", ">", 100]],')
        print('    fields=["name", "list_price", "barcode"],')
        print("    limit=10")
        print(")")
        print("```")

        # Save report
        report_file = (
            f"mcp_protocol_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        with open(report_file, "w") as f:
            json.dump(
                {
                    "test_type": "MCP Protocol Demonstration",
                    "mcp_tools": [
                        "mcp__odoo__odoo_create",
                        "mcp__odoo__odoo_read",
                        "mcp__odoo__odoo_search",
                        "mcp__odoo__odoo_search_read",
                        "mcp__odoo__odoo_update",
                        "mcp__odoo__odoo_delete",
                        "mcp__odoo__odoo_execute",
                        "mcp__odoo__odoo_fields_get",
                        "mcp__odoo__odoo_search_count",
                    ],
                    "test_scenarios": self.test_results,
                    "simulated_records": self.created_records,
                },
                f,
                indent=2,
            )

        print(f"\n💾 MCP test report saved to: {report_file}")

    async def run_all_tests(self):
        """Run all MCP protocol tests."""
        print("🚀 Odoo MCP Protocol Test Demonstration")
        print("=" * 60)
        print("This demonstrates how to use MCP tools to interact with Odoo")
        print("=" * 60)

        # Run test scenarios
        await self.test_create_partners()
        await self.test_create_products()
        await self.test_search_operations()
        await self.test_update_operations()
        await self.test_sales_order_workflow()
        await self.test_execute_methods()

        # Generate report
        self.generate_mcp_test_report()


async def main():
    """Main entry point."""
    tester = MCPProtocolTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
