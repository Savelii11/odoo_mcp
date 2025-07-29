"""Final Working Streamlit UI for Odoo MCP Agent - PRODUCTION READY with Anthropic Claude"""

import streamlit as st
import asyncio
from agents import Agent, Runner
from agents.mcp import MCPServerStdio
from openai import AsyncOpenAI
from agents.models.openai_chatcompletions import OpenAIChatCompletionsModel
import os
from dotenv import load_dotenv
import logging
import json
import time

# Load environment variables
load_dotenv()


# Create OpenAI-compatible client for Anthropic Claude
def create_claude_client():
    """Create AsyncOpenAI client configured for Anthropic"""
    if os.getenv("ANTHROPIC_API_KEY"):
        return AsyncOpenAI(
            base_url="https://api.anthropic.com/v1/", api_key=os.getenv("ANTHROPIC_API_KEY")
        )
    return None


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page config
st.set_page_config(page_title="Odoo AI Assistant", page_icon="🤖", layout="wide")

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []


def run_query_streaming(query):
    """Run a query using the agent with streaming (synchronous wrapper)"""

    async def _run_query_streaming():
        try:
            # Use proven async context manager pattern
            async with MCPServerStdio(
                params={
                    "command": "uv",
                    "args": ["run", "odoo-mcp-server"],
                }
            ) as mcp_server:
                # Create agent with appropriate model configuration
                claude_client = create_claude_client()

                if claude_client:
                    # Use Anthropic Claude with OpenAI-compatible client
                    model = OpenAIChatCompletionsModel(
                        model="claude-sonnet-4-20250514", openai_client=claude_client
                    )
                else:
                    # Use standard OpenAI model
                    model = os.getenv("OPENAI_MODEL", "gpt-4o")

                agent = Agent(
                    name="Odoo Assistant",
                    instructions="""You are a highly capable AI assistant with access to Odoo ERP system through MCP server.

                    CRITICAL INSTRUCTIONS FOR TOOL USAGE:
                    - Always use instance_id "default" for all Odoo operations
                    - To list partners: Use odoo_search_simple with field="id", operator=">", value="0" first,
                      then use odoo_read with those IDs and fields=["id", "name", "email", "phone"]
                    - Available tools: odoo_search_simple, odoo_read, odoo_create, odoo_update, odoo_delete, odoo_fields_get
                    - Use basic fields only: id, name, email, phone, street, city, country_id
                    - For search operations, always specify field, operator, and value

                    You can help users with:
                    - Creating, reading, updating, and deleting Odoo records
                    - Searching for records based on various criteria
                    - Managing business workflows in Odoo
                    - Generating reports and insights from Odoo data
                    - Analyzing business patterns and providing insights

                    Always be precise, helpful, and provide detailed explanations. When working with Odoo data,
                    ensure you understand the user's requirements clearly before making any changes.""",
                    model=model,
                    mcp_servers=[mcp_server],
                )

                # Check if using Claude (Anthropic) - use non-streaming for now due to compatibility
                if claude_client:
                    # Send processing messages
                    yield ("processing", "🤔 Thinking...")
                    await asyncio.sleep(0.1)  # Small delay to ensure UI updates
                    
                    # Use non-streaming mode for Anthropic
                    yield ("processing", "🔍 Analyzing your request...")
                    
                    # Create a simple progress tracker
                    start_time = time.time()
                    
                    result = await Runner.run(
                        agent,
                        query,
                        max_turns=40,
                    )
                    
                    elapsed = time.time() - start_time
                    if elapsed > 2:
                        yield ("processing", "⚙️ Processing tools...")
                        await asyncio.sleep(0.1)
                    
                    yield ("processing", "📝 Preparing response...")
                    
                    # Extract response
                    if hasattr(result, "final_output"):
                        response = result.final_output
                    elif hasattr(result, "messages") and result.messages:
                        response = result.messages[-1].content
                    else:
                        response = str(result)
                    
                    # Extract tool calls
                    tool_calls = []
                    if hasattr(result, "new_items"):
                        for item in result.new_items:
                            if type(item).__name__ == "ToolCallItem" and hasattr(item, "raw_item"):
                                raw = item.raw_item
                                if hasattr(raw, "name") and hasattr(raw, "arguments"):
                                    tool_calls.append({
                                        "name": raw.name,
                                        "arguments": raw.arguments,
                                    })
                    
                    # Remove duplicates
                    seen = set()
                    unique_tools = []
                    for tool in tool_calls:
                        key = f"{tool['name']}:{tool['arguments']}"
                        if key not in seen:
                            seen.add(key)
                            unique_tools.append(tool)
                    
                    # Return in expected format
                    yield ("final", (response, unique_tools))
                    return
                
                # Use streaming mode for OpenAI
                result = Runner.run_streamed(
                    agent,
                    query,
                    max_turns=40,  # Increased from default to allow more complex interactions
                )

                # Stream data containers
                tool_calls = []
                messages = []
                final_response = ""

                # Process streaming events
                async for event in result.stream_events():
                    if event.type == "run_item_stream_event":
                        if event.name == "tool_called":
                            # Extract tool information from the event
                            if hasattr(event.item, "raw_item"):
                                raw = event.item.raw_item
                                if hasattr(raw, "name") and hasattr(raw, "arguments"):
                                    tool_info = {
                                        "name": raw.name,
                                        "arguments": raw.arguments,
                                    }
                                    tool_calls.append(tool_info)
                                    # Yield tool call event for real-time display
                                    yield ("tool", tool_info)
                        elif event.name == "message_output_created":
                            # Message content
                            if hasattr(event.item, "raw_item") and hasattr(event.item.raw_item, "content"):
                                content = event.item.raw_item.content
                                messages.append(content)
                    elif event.type == "raw_response_event":
                        # Raw streaming content
                        if hasattr(event.data, "content") and event.data.content:
                            yield ("content", event.data.content)

                # Get final result
                final_result = await result
                if hasattr(final_result, "final_output"):
                    final_response = final_result.final_output
                elif messages:
                    final_response = messages[-1]
                else:
                    final_response = str(final_result)

                # Remove duplicate tools
                seen = set()
                unique_tools = []
                for tool in tool_calls:
                    key = f"{tool['name']}:{tool['arguments']}"
                    if key not in seen:
                        seen.add(key)
                        unique_tools.append(tool)

                yield ("final", (final_response, unique_tools))

        except Exception as e:
            logger.error(f"Query failed: {e}")
            raise e

    # Return the async generator
    return _run_query_streaming()


async def get_available_tools():
    """Get list of available MCP tools"""
    try:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        server_params = StdioServerParameters(
            command="uv", args=["run", "odoo-mcp-server"], env=None
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await session.list_tools()
                return [(tool.name, tool.description) for tool in tools.tools]
    except Exception as e:
        return [("Error", f"Could not load tools: {str(e)}")]


def test_connection():
    """Test connection to verify setup"""
    async def _test():
        try:
            async with MCPServerStdio(
                params={
                    "command": "uv",
                    "args": ["run", "odoo-mcp-server"],
                }
            ) as mcp_server:
                agent = Agent(
                    name="Odoo Assistant",
                    instructions="Test connection to Odoo. Use instance_id 'default'.",
                    model="gpt-4o",
                    mcp_servers=[mcp_server]
                )
                
                result = await Runner.run(agent, "List the first 2 partners in Odoo")
                response = result.final_output if hasattr(result, 'final_output') else str(result)
                
                if "Admin" in response or "partner" in response.lower():
                    return True, "Connection successful! Found partner data."
                else:
                    return False, f"Unexpected response: {response}"
        except Exception as e:
            return False, str(e)
    
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        result = loop.run_until_complete(_test())
        loop.close()
        return result
    except Exception as e:
        return False, str(e)


# Main UI
st.title("🤖 Odoo AI Assistant")
st.markdown("Production-ready interface to interact with your Odoo system")

# Sidebar
with st.sidebar:
    st.header("System Status")

    # Show which AI model is being used
    if os.getenv("ANTHROPIC_API_KEY"):
        st.success("🤖 **AI Model**: Claude 4 Sonnet (Anthropic)")
        st.caption("Using Anthropic API (Note: Real-time tool display not available)")
    else:
        model_name = os.getenv("OPENAI_MODEL", "gpt-4o")
        st.info(f"🤖 **AI Model**: {model_name} (OpenAI)")
        st.caption("Real-time tool display enabled with streaming")

    # Test connection button
    if st.button("🔍 Test Connection"):
        with st.spinner("Testing connection..."):
            success, message = test_connection()
            if success:
                st.success("✅ " + message)
            else:
                st.error("❌ " + message)

    st.divider()

    # Available MCP Tools (collapsible)
    with st.expander("🛠️ Available MCP Tools", expanded=False):
        if st.button("🔄 Load Tools"):
            with st.spinner("Loading available tools..."):
                try:
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    tools = loop.run_until_complete(get_available_tools())
                    loop.close()

                    st.session_state.mcp_tools = tools
                    st.success(f"✅ Loaded {len(tools)} tools")
                except Exception as e:
                    st.error(f"❌ Failed to load tools: {str(e)}")

        if "mcp_tools" in st.session_state:
            st.markdown("**Available Tools:**")
            for tool_name, tool_desc in st.session_state.mcp_tools:
                with st.expander(f"📋 {tool_name}", expanded=False):
                    st.text(tool_desc)
        else:
            st.info("Click 'Load Tools' to see available MCP tools")

    st.divider()

    # Example queries
    st.subheader("Example Queries")
    examples = [
        "List all partners in Odoo",
        "Show me available Odoo models",
        "Search for customers with email containing 'gmail'",
        "What fields are available on res.partner model?",
        "Create a new product called 'Office Chair' with price 250",
    ]

    for example in examples:
        if st.button(example, key=f"ex_{hash(example)}"):
            st.session_state.next_prompt = example

# Chat interface
st.header("💬 Chat with Odoo")

# Display messages
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

        # Display tool calls if available (for assistant messages)
        if message["role"] == "assistant" and "tool_calls" in message and message["tool_calls"]:
            with st.expander(f"🛠️ Tools Used ({len(message['tool_calls'])})"):
                for tool in message["tool_calls"]:
                    st.markdown(f"**{tool['name']}**")
                    try:
                        # Pretty print JSON arguments
                        import json

                        args = json.loads(tool["arguments"])
                        st.code(json.dumps(args, indent=2), language="json")
                    except Exception:
                        # Fallback to raw display if not valid JSON
                        st.code(tool["arguments"], language="text")

# Chat input
if prompt := st.chat_input("Ask me anything about your Odoo system...") or st.session_state.get(
    "next_prompt"
):
    if "next_prompt" in st.session_state:
        prompt = st.session_state.next_prompt
        del st.session_state.next_prompt

    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate response
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        tool_placeholder = st.container()
        
        # Containers for streaming data (using dict for mutable access in closure)
        stream_data = {
            "response_text": "",
            "tool_calls": [],
            "displayed_tools": set()
        }
        
        # Process streaming response
        async def process_stream():
            
            async for event_type, data in run_query_streaming(prompt):
                if event_type == "processing":
                    # Show processing indicator
                    message_placeholder.markdown(f"{data}")
                
                elif event_type == "tool":
                    # Real-time tool display
                    tool_key = f"{data['name']}:{data['arguments']}"
                    if tool_key not in stream_data["displayed_tools"]:
                        stream_data["displayed_tools"].add(tool_key)
                        with tool_placeholder:
                            with st.expander(f"🛠️ Using: {data['name']}", expanded=True):
                                try:
                                    args = json.loads(data["arguments"])
                                    st.code(json.dumps(args, indent=2), language="json")
                                except Exception:
                                    st.code(data["arguments"], language="text")
                
                elif event_type == "content":
                    # Streaming content (if available)
                    stream_data["response_text"] += data
                    message_placeholder.markdown(stream_data["response_text"] + "▌")
                
                elif event_type == "final":
                    # Final response and all tools
                    final_response, all_tools = data
                    stream_data["response_text"] = final_response
                    stream_data["tool_calls"] = all_tools
                    message_placeholder.markdown(stream_data["response_text"])
                    
                    # Display tools after completion for non-streaming mode
                    if stream_data["tool_calls"]:
                        with tool_placeholder:
                            # Show all tools at once for Claude
                            for tool in stream_data["tool_calls"]:
                                with st.expander(f"🛠️ Used: {tool['name']}", expanded=False):
                                    try:
                                        args = json.loads(tool["arguments"])
                                        st.code(json.dumps(args, indent=2), language="json")
                                    except Exception:
                                        st.code(tool["arguments"], language="text")
            
            return stream_data["response_text"], stream_data["tool_calls"]

        try:
            # Run the async stream processing
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            response, tool_calls = loop.run_until_complete(process_stream())
            loop.close()

            # Store message with tool information
            message_data = {"role": "assistant", "content": response}
            if tool_calls:
                message_data["tool_calls"] = tool_calls
            st.session_state.messages.append(message_data)

        except Exception as e:
            error_msg = f"Error: {str(e)}"
            message_placeholder.error(error_msg)
            st.session_state.messages.append({"role": "assistant", "content": error_msg})
            logger.error(f"Query processing failed: {e}")

# Footer
st.divider()
st.caption("Built with OpenAI Agents SDK and Odoo MCP Server | Production Ready ✅")

# Instructions
with st.expander("ℹ️ How to Use"):
    st.markdown("""
    ### Getting Started
    1. **Test Connection**: Click "Test Connection" to verify your setup
    2. **Environment**: Ensure your `.env` file has correct Odoo credentials:
       ```
       ODOO_URL=https://your-odoo-instance.com
       ODOO_DATABASE=your_database
       ODOO_USERNAME=your_username
       ODOO_PASSWORD=your_password
       OPENAI_API_KEY=your_openai_key
       ```
    3. **Chat**: Type questions or use example queries

    ### Example Queries
    - "List all partners in Odoo"
    - "Create a new customer called 'ABC Company'"
    - "Search for products with name containing 'chair'"
    - "What fields are available on the product.product model?"
    - "Update partner with ID 3 to have email 'new@email.com'"

    ### Features
    - ✅ Real-time Odoo data access
    - ✅ Create, read, update, delete operations
    - ✅ Smart search and filtering
    - ✅ Field schema inspection
    - ✅ Error handling and validation
    """)
