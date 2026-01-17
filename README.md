# Weaver MCP

MCP server for Entity Resolution debugging, data quality analysis, and schema evolution support.

## Overview

Weaver helps developers working on Entity Resolution (ER) projects by providing tools to:

- **Profile data sources** - Understand data quality, nulls, cardinality, and identify blocking key candidates
- **Debug matching failures** - Trace why entities don't match when they should (coming in Phase 1)
- **Visualize match graphs** - Understand how entities cluster together (coming in Phase 1)
- **Evolve schemas** - Get data-driven suggestions for schema improvements (coming in Phase 2)

## Installation

### Development Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/weaver-mcp.git
cd weaver-mcp

# Install dependencies (requires Python 3.11+)
uv sync

# Run the server directly
uv run weaver-mcp
```

### Using with Claude Desktop

Add to your `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or equivalent on other platforms:

```json
{
  "mcpServers": {
    "weaver": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/weaver-mcp", "weaver-mcp"]
    }
  }
}
```

Then restart Claude Desktop. You should see the Weaver tools available.

### Using with Claude Code / Cursor

The MCP server works with any MCP-compatible client. Configuration varies by tool - check their documentation for MCP server setup.

## Available Tools (Phase 0)

### `profile_data_source`

Analyzes a CSV or Parquet file to understand data quality and identify potential blocking keys.

**Parameters:**
- `source_path` (required): Path to the CSV/Parquet file
- `sample_size` (optional): Limit analysis to N rows for large files

**Example usage in Claude:**

```
Can you profile the data in examples/sample_data/music_tracks.csv?
```

**Returns:**
- Record counts and duplicate statistics
- Column-level analysis (types, nulls, cardinality)
- Suggested blocking key candidates ranked by suitability
- Data quality flags and warnings

#### Blocking Key Scoring

Blocking keys are columns used to partition records into groups before comparing them for matches. Good blocking keys balance selectivity (not too broad) with coverage (not too narrow).

**Scoring criteria:**

| Cardinality Ratio | Score | Interpretation |
|-------------------|-------|----------------|
| 0.01 - 0.50 | `cardinality × 2` (max 1.0) | Ideal range for blocking keys |
| > 0.50 | 0.30 | Too unique (e.g., IDs) - consider prefixes or n-grams |
| < 0.01 | excluded | Too few distinct values to be useful |

**Additional filters:**
- Columns with >20% null values are excluded (nulls can't be used for blocking)

**Example interpretation:**
- Score 0.8: Excellent blocking key candidate
- Score 0.4-0.6: Good candidate, may benefit from combination with other keys
- Score 0.3: High cardinality warning - use derived features (first 3 chars, phonetic encoding, etc.)

## Example Data

The `examples/sample_data/` directory contains sample datasets for testing:

- `music_tracks.csv` - Music catalog data with intentional duplicates and quality issues

Try profiling it:

```bash
# From within Claude Desktop after setup
"Can you profile examples/sample_data/music_tracks.csv?"
```

## Project Structure

```
weaver-mcp/
├── src/weaver/
│   ├── server.py           # MCP server entry point
│   ├── tools/
│   │   └── profiling.py    # Data profiling tools
│   ├── db/
│   │   └── duckdb.py       # DuckDB analytical queries
│   └── schemas/
│       └── tool_inputs.py  # Pydantic models for validation
├── examples/
│   └── sample_data/        # Test datasets
├── tests/                  # Test suite
└── pyproject.toml
```

## Roadmap

See ROADMAP.md for detailed development phases.

**Current Status:** Phase 0 - Foundation ✅
- ✅ Project scaffolding
- ✅ `profile_data_source` tool
- ✅ DuckDB integration for CSV/Parquet
- ✅ Example data

**Next Up:** Phase 1 - Core Debugging Tools
- `analyze_missing_edge` - Debug why entities don't match
- `visualize_match_path` - Graph match relationships
- Postgres integration for resolved entities

## Development

### Running Tests

```bash
uv run pytest
```

### Adding New Tools

1. Implement the tool function in `src/weaver/tools/`
2. Add Pydantic input model in `src/weaver/schemas/tool_inputs.py`
3. Register tool in `src/weaver/server.py` `list_tools()` and `call_tool()`
4. Add tests in `tests/`
5. Update this README

## Design Principles

1. **Data over code** - Return structured JSON, let agents/tools render
2. **Composable tools** - Each tool does one thing well
3. **Developer-first** - Optimize for terminal/notebook workflows
4. **Performance-aware** - Sample when possible, document tradeoffs
5. **Generic backends** - Start with Postgres + CSV/Parquet, expand later

## Contributing

Contributions welcome! Please open an issue to discuss major changes.

## License

MIT

## Questions?

Open an issue or reach out to the maintainers.
