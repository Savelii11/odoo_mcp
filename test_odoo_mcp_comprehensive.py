#!/usr/bin/env python3
"""Comprehensive test script for Odoo MCP Server."""

import asyncio
import json
import os
import sys
from datetime import datetime
from typing import Any

# Add the src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from odoo_mcp.connection import ConnectionPoolManager, OdooConnectionConfig
from odoo_mcp.tools import OdooTools


class OdooMCPTester:
    """Test harness for Odoo MCP Server functionality."""

    def __init__(self):
        self.connection_pool = ConnectionPoolManager()
        self.tools = None
        self.test_results = []
        self.created_records = {
            "partners": [],
            "products": [],
            "categories": [],
            "sales_orders": [],
        }

    async def setup(self):
        """Initialize connection and tools."""
        print("🔧 Setting up test environment...")

        # Load environment variables
        from dotenv import load_dotenv

        load_dotenv()

        # Initialize connection pool
        await self.connection_pool.initialize()

        # Create connection config
        config = OdooConnectionConfig(
            url=os.getenv("ODOO_URL"),
            database=os.getenv("ODOO_DATABASE"),
            username=os.getenv("ODOO_USERNAME"),
            password=os.getenv("ODOO_PASSWORD"),
            timeout=30,
            max_connections=10,
        )

        # Add connection
        await self.connection_pool.add_connection("test", config)

        # Initialize tools
        self.tools = OdooTools(self.connection_pool)

        print("✅ Setup complete!")

    async def cleanup(self):
        """Clean up created records and connections."""
        print("\n🧹 Cleaning up test data...")

        # Delete created records in reverse order
        cleanup_order = [
            ("sales_orders", "sale.order"),
            ("products", "product.product"),
            ("categories", "product.category"),
            ("partners", "res.partner"),
        ]

        for record_type, model in cleanup_order:
            if self.created_records[record_type]:
                try:
                    await self.tools.delete(
                        instance_id="test",
                        model=model,
                        ids=self.created_records[record_type],
                    )
                    print(
                        f"  ✅ Deleted {len(self.created_records[record_type])} {record_type}"
                    )
                except Exception as e:
                    print(f"  ⚠️  Failed to delete {record_type}: {e}")

        # Cleanup connection pool
        await self.connection_pool.cleanup()
        print("✅ Cleanup complete!")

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
            print(f"  ✅ {test_name}")
            if result:
                print(f"     Result: {result}")
        else:
            print(f"  ❌ {test_name}")
            if error:
                print(f"     Error: {error}")

    async def test_connection(self):
        """Test basic connection."""
        print("\n🔌 Testing Connection...")

        try:
            # Test connection by getting server version
            result = await self.tools.execute(
                instance_id="test",
                model="ir.module.module",
                method="search_count",
                args=[[]],
            )
            self.log_result("Connection test", True, f"Found {result} modules")
        except Exception as e:
            self.log_result("Connection test", False, error=str(e))

    async def test_create_partners(self):
        """Test creating partner records."""
        print("\n👥 Testing Partner Creation...")

        partners_to_create = [
            {
                "name": "Test Company ABC",
                "is_company": True,
                "street": "123 Test Street",
                "city": "Test City",
                "zip": "12345",
                "country_id": 233,  # United States
                "phone": "+1-555-0123",
                "email": "contact@testcompany.com",
                "website": "https://testcompany.example.com",
            },
            {
                "name": "John Doe",
                "is_company": False,
                "street": "456 Sample Avenue",
                "city": "Sample Town",
                "zip": "67890",
                "country_id": 233,
                "phone": "+1-555-4567",
                "email": "john.doe@example.com",
                "function": "CEO",
            },
            {
                "name": "Jane Smith",
                "is_company": False,
                "email": "jane.smith@example.com",
                "function": "Sales Manager",
            },
        ]

        for partner_data in partners_to_create:
            try:
                partner_id = await self.tools.create(
                    instance_id="test", model="res.partner", values=partner_data
                )
                self.created_records["partners"].append(partner_id)
                self.log_result(
                    f"Create partner '{partner_data['name']}'",
                    True,
                    f"ID: {partner_id}",
                )

                # Set the first company as parent for individuals
                if (
                    partner_data.get("is_company")
                    and len(self.created_records["partners"]) == 1
                ):
                    pass
                elif (
                    not partner_data.get("is_company")
                    and "company_id" not in partner_data
                ):
                    # Update individual partners to link to company
                    await self.tools.update(
                        instance_id="test",
                        model="res.partner",
                        ids=[partner_id],
                        values={"parent_id": self.created_records["partners"][0]},
                    )
            except Exception as e:
                self.log_result(
                    f"Create partner '{partner_data['name']}'", False, error=str(e)
                )

    async def test_create_products(self):
        """Test creating product records."""
        print("\n📦 Testing Product Creation...")

        # First create product categories
        categories = [
            {"name": "Test Electronics", "parent_id": False},
            {
                "name": "Test Computers",
                "parent_id": False,
            },  # Will update parent after creation
            {"name": "Test Accessories", "parent_id": False},
        ]

        for i, cat_data in enumerate(categories):
            try:
                cat_id = await self.tools.create(
                    instance_id="test", model="product.category", values=cat_data
                )
                self.created_records["categories"].append(cat_id)

                # Set parent for subcategories
                if i > 0:
                    await self.tools.update(
                        instance_id="test",
                        model="product.category",
                        ids=[cat_id],
                        values={"parent_id": self.created_records["categories"][0]},
                    )

                self.log_result(
                    f"Create category '{cat_data['name']}'", True, f"ID: {cat_id}"
                )
            except Exception as e:
                self.log_result(
                    f"Create category '{cat_data['name']}'", False, error=str(e)
                )

        # Create products
        products = [
            {
                "name": "Test Laptop Pro",
                "type": "product",
                "categ_id": self.created_records["categories"][1]
                if len(self.created_records["categories"]) > 1
                else 1,
                "list_price": 1299.99,
                "standard_price": 899.00,
                "weight": 2.5,
                "barcode": "TEST-LAPTOP-001",
                "description_sale": "High-performance test laptop with cutting-edge features",
            },
            {
                "name": "Test Wireless Mouse",
                "type": "product",
                "categ_id": self.created_records["categories"][2]
                if len(self.created_records["categories"]) > 2
                else 1,
                "list_price": 49.99,
                "standard_price": 25.00,
                "weight": 0.1,
                "barcode": "TEST-MOUSE-001",
                "description_sale": "Ergonomic wireless mouse for testing",
            },
            {
                "name": "Test USB Cable",
                "type": "product",
                "categ_id": self.created_records["categories"][2]
                if len(self.created_records["categories"]) > 2
                else 1,
                "list_price": 9.99,
                "standard_price": 3.50,
                "weight": 0.05,
                "barcode": "TEST-CABLE-001",
            },
        ]

        for prod_data in products:
            try:
                prod_id = await self.tools.create(
                    instance_id="test", model="product.product", values=prod_data
                )
                self.created_records["products"].append(prod_id)
                self.log_result(
                    f"Create product '{prod_data['name']}'", True, f"ID: {prod_id}"
                )
            except Exception as e:
                self.log_result(
                    f"Create product '{prod_data['name']}'", False, error=str(e)
                )

    async def test_read_operations(self):
        """Test read operations."""
        print("\n📖 Testing Read Operations...")

        if self.created_records["partners"]:
            try:
                # Read specific fields
                partners = await self.tools.read(
                    instance_id="test",
                    model="res.partner",
                    ids=self.created_records["partners"],
                    fields=["name", "email", "phone", "city"],
                )
                self.log_result(
                    "Read partners with specific fields",
                    True,
                    f"Read {len(partners)} partners",
                )

                # Read all fields
                partner_full = await self.tools.read(
                    instance_id="test",
                    model="res.partner",
                    ids=[self.created_records["partners"][0]],
                )
                self.log_result(
                    "Read partner with all fields",
                    True,
                    f"Partner has {len(partner_full[0])} fields",
                )
            except Exception as e:
                self.log_result("Read operations", False, error=str(e))

    async def test_search_operations(self):
        """Test search and search_read operations."""
        print("\n🔍 Testing Search Operations...")

        # Test basic search
        try:
            # Search for companies
            company_ids = await self.tools.search(
                instance_id="test",
                model="res.partner",
                domain=[["is_company", "=", True]],
                limit=10,
            )
            self.log_result(
                "Search companies", True, f"Found {len(company_ids)} companies"
            )

            # Search with complex domain
            test_partners = await self.tools.search(
                instance_id="test",
                model="res.partner",
                domain=[
                    "|",
                    ["email", "ilike", "@example.com"],
                    ["name", "ilike", "Test"],
                ],
                limit=20,
            )
            self.log_result(
                "Search with OR condition", True, f"Found {len(test_partners)} partners"
            )

            # Search and read in one operation
            products = await self.tools.search_read(
                instance_id="test",
                model="product.product",
                domain=[["list_price", ">", 10]],
                fields=["name", "list_price", "barcode"],
                limit=5,
                order="list_price desc",
            )
            self.log_result(
                "Search and read products", True, f"Found {len(products)} products"
            )

            # Count records
            partner_count = await self.tools.search_count(
                instance_id="test",
                model="res.partner",
                domain=[["is_company", "=", False]],
            )
            self.log_result(
                "Count individual partners", True, f"Count: {partner_count}"
            )

        except Exception as e:
            self.log_result("Search operations", False, error=str(e))

    async def test_update_operations(self):
        """Test update operations."""
        print("\n✏️ Testing Update Operations...")

        if self.created_records["partners"]:
            try:
                # Update partner
                await self.tools.update(
                    instance_id="test",
                    model="res.partner",
                    ids=[self.created_records["partners"][0]],
                    values={
                        "comment": f'Updated on {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
                        "website": "https://updated.example.com",
                    },
                )
                self.log_result("Update partner comment and website", True)

                # Bulk update products
                if self.created_records["products"]:
                    await self.tools.update(
                        instance_id="test",
                        model="product.product",
                        ids=self.created_records["products"],
                        values={"active": True},
                    )
                    self.log_result(
                        "Bulk update products",
                        True,
                        f"Updated {len(self.created_records['products'])} products",
                    )
            except Exception as e:
                self.log_result("Update operations", False, error=str(e))

    async def test_fields_get(self):
        """Test fields_get operation."""
        print("\n🔧 Testing Fields Get...")

        try:
            # Get all fields for res.partner
            all_fields = await self.tools.fields_get(
                instance_id="test", model="res.partner"
            )
            self.log_result(
                "Get all partner fields", True, f"Found {len(all_fields)} fields"
            )

            # Get specific fields
            specific_fields = await self.tools.fields_get(
                instance_id="test",
                model="product.product",
                fields=["name", "list_price", "type", "categ_id"],
            )
            self.log_result(
                "Get specific product fields",
                True,
                f"Retrieved {len(specific_fields)} field definitions",
            )
        except Exception as e:
            self.log_result("Fields get operations", False, error=str(e))

    async def test_execute_methods(self):
        """Test execute method for custom operations."""
        print("\n⚡ Testing Execute Methods...")

        try:
            # Get default values for a model
            defaults = await self.tools.execute(
                instance_id="test",
                model="res.partner",
                method="default_get",
                args=[["name", "is_company", "customer_rank"]],
            )
            self.log_result("Get default values", True, f"Defaults: {defaults}")

            # Name search
            if self.created_records["partners"]:
                name_results = await self.tools.execute(
                    instance_id="test",
                    model="res.partner",
                    method="name_search",
                    args=["Test"],
                    kwargs={"limit": 5},
                )
                self.log_result(
                    "Name search", True, f"Found {len(name_results)} matches"
                )

        except Exception as e:
            self.log_result("Execute operations", False, error=str(e))

    async def test_sales_order_workflow(self):
        """Test creating a complete sales order workflow."""
        print("\n🛒 Testing Sales Order Workflow...")

        if not self.created_records["partners"] or not self.created_records["products"]:
            self.log_result(
                "Sales order workflow",
                False,
                error="No partners or products available for testing",
            )
            return

        try:
            # Create sales order
            order_vals = {
                "partner_id": self.created_records["partners"][0],
                "date_order": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "note": "Test order created by MCP server test",
            }

            order_id = await self.tools.create(
                instance_id="test", model="sale.order", values=order_vals
            )
            self.created_records["sales_orders"].append(order_id)
            self.log_result("Create sales order", True, f"Order ID: {order_id}")

            # Add order lines
            for i, product_id in enumerate(self.created_records["products"][:2]):
                line_vals = {
                    "order_id": order_id,
                    "product_id": product_id,
                    "product_uom_qty": i + 1,
                    "price_unit": 100.00 * (i + 1),
                }

                line_id = await self.tools.create(
                    instance_id="test", model="sale.order.line", values=line_vals
                )
                self.log_result(f"Add order line {i+1}", True, f"Line ID: {line_id}")

            # Read complete order with lines
            order_data = await self.tools.read(
                instance_id="test",
                model="sale.order",
                ids=[order_id],
                fields=["name", "partner_id", "amount_total", "order_line", "state"],
            )
            self.log_result(
                "Read complete sales order",
                True,
                f"Order {order_data[0]['name']} - Total: {order_data[0]['amount_total']}",
            )

        except Exception as e:
            self.log_result("Sales order workflow", False, error=str(e))

    def generate_report(self):
        """Generate test report."""
        print("\n📊 Test Report")
        print("=" * 60)

        # Summary
        successful = sum(1 for r in self.test_results if r["success"])
        failed = sum(1 for r in self.test_results if not r["success"])

        print(f"Total Tests: {len(self.test_results)}")
        print(f"✅ Successful: {successful}")
        print(f"❌ Failed: {failed}")
        print(f"Success Rate: {(successful/len(self.test_results)*100):.1f}%")

        # Created records summary
        print("\n📝 Created Records:")
        for record_type, ids in self.created_records.items():
            if ids:
                print(f"  - {record_type}: {len(ids)} records (IDs: {ids})")

        # Save detailed report
        report_file = (
            f"odoo_mcp_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        with open(report_file, "w") as f:
            json.dump(
                {
                    "summary": {
                        "total_tests": len(self.test_results),
                        "successful": successful,
                        "failed": failed,
                        "success_rate": f"{(successful/len(self.test_results)*100):.1f}%",
                    },
                    "created_records": self.created_records,
                    "test_results": self.test_results,
                    "odoo_instance": os.getenv("ODOO_URL"),
                },
                f,
                indent=2,
            )

        print(f"\n💾 Detailed report saved to: {report_file}")

        # Generate Odoo URLs
        base_url = os.getenv("ODOO_URL")
        print("\n🔗 View created records in Odoo:")

        if self.created_records["partners"]:
            ",".join(map(str, self.created_records["partners"]))
            print(
                f"  Partners: {base_url}/web#action=res.partner&model=res.partner&view_type=list&cids=1&menu_id=\n"
                f"           Direct: {base_url}/web#id={self.created_records['partners'][0]}&action=res.partner&model=res.partner&view_type=form"
            )

        if self.created_records["products"]:
            ",".join(map(str, self.created_records["products"]))
            print(
                f"  Products: {base_url}/web#action=product.product_template_action_product&model=product.product&view_type=list\n"
                f"           Direct: {base_url}/web#id={self.created_records['products'][0]}&action=product.product_template_action_product&model=product.product&view_type=form"
            )

        if self.created_records["sales_orders"]:
            print(
                f"  Sales Orders: {base_url}/web#action=sale.action_quotations&model=sale.order&view_type=list\n"
                f"              Direct: {base_url}/web#id={self.created_records['sales_orders'][0]}&action=sale.action_quotations&model=sale.order&view_type=form"
            )

    async def run_all_tests(self):
        """Run all tests."""
        print("🚀 Starting Odoo MCP Server Tests")
        print("=" * 60)

        try:
            await self.setup()

            # Run tests in order
            await self.test_connection()
            await self.test_create_partners()
            await self.test_create_products()
            await self.test_read_operations()
            await self.test_search_operations()
            await self.test_update_operations()
            await self.test_fields_get()
            await self.test_execute_methods()
            await self.test_sales_order_workflow()

            # Generate report
            self.generate_report()

        except Exception as e:
            print(f"\n❌ Fatal error: {e}")
        finally:
            # Always cleanup
            await self.cleanup()


async def main():
    """Main entry point."""
    tester = OdooMCPTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    asyncio.run(main())
