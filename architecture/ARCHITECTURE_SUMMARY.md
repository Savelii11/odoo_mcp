# Odoo MCP Server - Architecture Summary

## Overview

The Odoo MCP Server provides a type-safe, async-first bridge between AI agents and Odoo ERP instances using the Model Context Protocol. Built with Python 3.13, FastMCP, and aiohttp, it delivers sub-second read operations and robust connection management.

## Key Architectural Principles

1. **Async-First Design**: Full async/await implementation for non-blocking I/O
2. **Type Safety**: 100% type annotation coverage with mypy strict mode
3. **Real Testing**: No mocks - all tests run against actual Odoo instances
4. **Connection Pooling**: Per-instance pools with rate limiting
5. **Security by Design**: Encrypted credentials, API key auth, input validation

## Component Overview

### Core Components

| Component | Responsibility | Key Technologies |
|-----------|---------------|------------------|
| **FastMCP Server** | MCP protocol handling | FastMCP, asyncio |
| **Connection Pool Manager** | Multi-instance connections | aiohttp, asyncio.Semaphore |
| **Async Odoo Client** | XML-RPC/JSON-RPC operations | Custom impl with aiohttp |
| **Tool Registry** | MCP tool implementations | Type-safe decorators |
| **Resource Handler** | URI-based resource access | URL parsing, caching |
| **Error Handler** | Retry logic, error translation | Exponential backoff |
| **Auth Manager** | Credential encryption | cryptography library |
| **Cache Layer** | Performance optimization | In-memory LRU |

### Architecture Layers

```
┌─────────────────────────────────────────┐
│          AI Agents (Claude)             │
├─────────────────────────────────────────┤
│         MCP Protocol Layer              │
├─────────────────────────────────────────┤
│         FastMCP Server Core             │
├─────────────────────────────────────────┤
│    Tool Registry │ Resource Handler     │
├─────────────────────────────────────────┤
│      Connection Pool Manager            │
├─────────────────────────────────────────┤
│        Async Client Layer               │
├─────────────────────────────────────────┤
│    XML-RPC │ JSON-RPC │ Error Handler  │
├─────────────────────────────────────────┤
│         External Odoo APIs              │
└─────────────────────────────────────────┘
```

## Key Design Decisions

### 1. Async Architecture (ADR-001)
- **Decision**: Full async with aiohttp
- **Benefit**: Handle 100+ concurrent operations
- **Trade-off**: Increased complexity for better performance

### 2. Connection Pooling (ADR-002)
- **Decision**: Per-instance connection pools
- **Benefit**: Isolation and rate limit control
- **Trade-off**: Higher memory usage for better reliability

### 3. Type Safety (ADR-003)
- **Decision**: 100% type coverage with TypedDict/Protocol
- **Benefit**: Catch errors at development time
- **Trade-off**: More verbose code for better maintainability

### 4. Testing Strategy (ADR-004)
- **Decision**: Real Odoo instance testing, no mocks
- **Benefit**: Actual compatibility verification
- **Trade-off**: Slower tests for higher confidence

## Performance Characteristics

| Operation | Target | Strategy |
|-----------|--------|----------|
| **Read Operations** | <1 second | Connection pooling, caching |
| **Write Operations** | <3 seconds | Async execution, retry logic |
| **Concurrent Requests** | 100+ | Semaphore-based rate limiting |
| **Connection Reuse** | >90% | Per-instance connection pools |

## Security Architecture

| Layer | Implementation | Purpose |
|-------|---------------|---------|
| **Network** | TLS 1.3+ only | Encrypted communication |
| **Authentication** | API keys + encrypted creds | Secure access control |
| **Authorization** | Per-instance isolation | Multi-tenant security |
| **Data Protection** | Input validation, no logging | Prevent data leaks |

## Testing Architecture

| Test Type | Coverage | Tools |
|-----------|----------|-------|
| **Unit Tests** | 90%+ | pytest, hypothesis |
| **Integration Tests** | All API operations | Real Odoo instance |
| **Performance Tests** | Concurrent operations | pytest-benchmark |
| **Type Checking** | 100% | mypy strict mode |

## Deployment Architecture

### Development Environment
```bash
# Local development with uv
uv venv
uv pip install -e ".[dev]"
uv run odoo-mcp-server

# Testing against source2.odoo.com
export ODOO_TEST_URL=https://source2.odoo.com
uv run pytest
```

### Production Deployment
```yaml
# Docker deployment
FROM python:3.13-slim
RUN pip install uv
COPY . /app
WORKDIR /app
RUN uv pip install .
CMD ["uv", "run", "odoo-mcp-server"]
```

## Monitoring & Observability

| Metric | Type | Purpose |
|--------|------|---------|
| **Request Rate** | Counter | Track API usage |
| **Response Time** | Histogram | Performance monitoring |
| **Error Rate** | Counter | Reliability tracking |
| **Connection Pool** | Gauge | Resource utilization |

## File Structure

```
odoo-mcp/
├── src/odoo_mcp/
│   ├── __init__.py
│   ├── server.py              # FastMCP server setup
│   ├── core/
│   │   ├── connection_pool.py # Connection management
│   │   ├── odoo_client.py     # Async XML-RPC client
│   │   ├── tool_registry.py   # MCP tool implementations
│   │   ├── resource_handler.py # Resource URI handling
│   │   └── error_handler.py   # Error management
│   ├── security/
│   │   └── auth_manager.py    # Credential encryption
│   ├── optimization/
│   │   ├── cache.py           # LRU cache
│   │   └── metrics.py         # Performance metrics
│   └── types/
│       └── odoo_types.py      # TypedDict definitions
├── tests/
│   ├── unit/                  # Unit tests
│   ├── integration/           # Real Odoo tests
│   └── conftest.py           # Test fixtures
├── architecture/              # This documentation
├── pyproject.toml            # Project configuration
├── .pre-commit-config.yaml   # Code quality hooks
└── Dockerfile                # Container definition
```

## Next Steps

1. **Implementation Phase**
   - Set up project structure with uv
   - Implement core async client
   - Create connection pool manager
   - Build MCP tool registry

2. **Testing Phase**
   - Configure source2.odoo.com access
   - Write comprehensive test suite
   - Performance benchmarking
   - Security audit

3. **Deployment Phase**
   - Container optimization
   - CI/CD pipeline setup
   - Monitoring integration
   - Documentation completion

## Success Metrics

- ✅ Sub-second read operations (95th percentile)
- ✅ 100+ concurrent connections supported
- ✅ 90%+ test coverage with real Odoo
- ✅ Zero security vulnerabilities
- ✅ 99.9% uptime in production