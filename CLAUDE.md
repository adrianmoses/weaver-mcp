# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Weaver is an MCP (Model Context Protocol) server for Entity Resolution (ER) debugging and data quality analysis. It provides tools to help developers working on ER projects profile data sources, debug matching failures, and evolve schemas based on data-driven insights.

**Current Status:** Phase 0 complete - Core profiling functionality implemented
**Next Phase:** Phase 1 - Core debugging tools (analyze_missing_edge, visualize_match_path)

## Essential Commands

### Development Setup
```bash
# Install dependencies (requires Python 3.11+)
uv sync

# Install with dev dependencies
uv sync --extra dev
```

### Testing
```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run specific test
uv run pytest tests/test_profiling.py::test_profile_data_source_basic -v
```

### Running the Server
```bash
# Run MCP server directly (for debugging)
uv run weaver-mcp

# Run example profiling script
uv run python examples/profile_example.py
```

### Claude Desktop Configuration
The server is meant to be used via MCP clients. Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "weaver": {
      "command": "uv",
      "args": ["run", "--directory", "/absolute/path/to/weaver-mcp", "weaver-mcp"]
    }
  }
}
```

## Architecture

### Core Components

**MCP Server** (`server.py`)
- Entry point for the MCP server
- Defines tool registration in `list_tools()`
- Routes tool calls in `call_tool()`
- All tool implementations must be registered here

**Tool Layer** (`tools/profiling.py`)
- Implements tool business logic
- Returns JSON-formatted results
- Async functions for non-blocking operations

**Database Layer** (`db/duckdb.py`)
- DuckDB for analytical queries on CSV/Parquet files
- No data loading required - queries files directly
- Fast statistical analysis and column profiling

**Input Validation** (`schemas/tool_inputs.py`)
- Pydantic models for type safety
- Not currently used but planned for future validation

### Data Flow

1. Claude Desktop/Code calls MCP server with tool request
2. `call_tool()` routes to appropriate tool implementation
3. Tool uses DuckDB to analyze files or Postgres (Phase 1+) for resolved entities
4. Tool returns structured JSON for agent rendering
5. Result displayed to user by Claude

### Design Principles

1. **Data over code** - Return structured JSON, let agents/tools render how they want
2. **Composable tools** - Each tool does one thing well
3. **Developer-first** - Optimize for terminal/notebook workflows
4. **Performance-aware** - Sample when possible, document tradeoffs clearly
5. **Generic backends** - Start with Postgres + CSV/Parquet, expand later

### Key Technical Decisions

**Why DuckDB?**
- Zero-copy access to CSV/Parquet files
- Blazing fast analytics without loading data
- Perfect for sampling large datasets

**Why Async?**
- ER queries can be slow (graph traversals, large joins)
- Non-blocking I/O keeps MCP responsive
- Prepares for async Postgres queries in Phase 1

**Why JSON Outputs?**
- Maximally composable between tools
- Agents can render as needed (tables, graphs, ASCII)
- Future-proof for different MCP clients

## Adding New Tools

When implementing new tools (especially for Phase 1+):

1. **Implement tool function** in `src/weaver/tools/` (e.g., `debugging.py`)
   - Make it async
   - Return structured JSON via `json.dumps()`
   - Include error handling with try/except

2. **Add to server registration** in `server.py`:
   - Add Tool definition in `list_tools()`
   - Add routing case in `call_tool()`

3. **Add Pydantic models** in `schemas/tool_inputs.py` (optional but recommended)

4. **Write tests** in `tests/test_<toolname>.py`

5. **Update documentation** in README.md

Example pattern:
```python
# tools/example.py
async def example_tool(param: str) -> str:
    try:
        result = {"data": param}
        return json.dumps(result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)

# server.py - add to list_tools()
Tool(
    name="example_tool",
    description="Does something useful",
    inputSchema={"type": "object", "properties": {...}}
)

# server.py - add to call_tool()
if name == "example_tool":
    result = await example_tool(arguments["param"])
    return [TextContent(type="text", text=result)]
```

## Phase 1 Roadmap Context

Next tools to implement (see ROADMAP.md for full details):

1. **analyze_missing_edge** - Debug why two entities don't match
   - Requires Postgres schema setup
   - Trace blocking key generation
   - Compare attribute values between entities

2. **visualize_match_path** - Show how entities connected
   - Graph traversal in Postgres
   - Return nodes/edges as JSON
   - Support depth limits

3. **Enhanced profiling**
   - Attribute-level distributions
   - Multi-file analysis

Infrastructure needed:
- Postgres connection management (asyncpg)
- Schema for resolved entities and match edges
- Graph traversal utilities

## File Structure

```
weaver-mcp/
├── src/weaver/
│   ├── server.py           # MCP server entry point
│   ├── tools/
│   │   └── profiling.py    # Data profiling implementation
│   ├── db/
│   │   └── duckdb.py       # DuckDB analytical queries
│   └── schemas/
│       └── tool_inputs.py  # Pydantic validation models
├── examples/
│   ├── profile_example.py  # Python usage example
│   └── sample_data/
│       └── music_tracks.csv
├── tests/                  # pytest test suite (not yet created)
└── pyproject.toml
```

Note: Despite PHASE0_SUMMARY.md mentioning a tests directory, it doesn't exist yet. Tests should be created when implementing new tools.

## Dependencies

- **mcp** - Model Context Protocol implementation
- **duckdb** - Fast analytical queries on files
- **asyncpg** - Async Postgres client (for Phase 1+)
- **polars** - Data processing library
- **pydantic** - Input validation
- **pytest** + **pytest-asyncio** - Testing (dev dependency)

All managed via `uv` - no need for manual pip/venv management.
