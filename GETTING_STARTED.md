# 🚀 Getting Started with Weaver MCP

## Congratulations! Phase 0 is Complete ✅

You now have a fully functional MCP server for Entity Resolution data profiling.

## What You Have

- **MCP Server** - Integrates with Claude Desktop, Claude Code, and Cursor
- **profile_data_source tool** - Analyzes CSV/Parquet files
- **Sample data** - Music tracks dataset for testing
- **Tests** - Verify everything works
- **Documentation** - Complete guides and roadmap

## Next Steps

### 1. Install Dependencies (On Your Local Machine)

```bash
cd weaver-mcp

# Install dependencies
uv sync

# Install dev dependencies (for testing)
uv sync --extra dev
```

**Note:** You'll need:
- Python 3.11+
- [uv](https://github.com/astral-sh/uv) - Install with: `curl -LsSf https://astral.sh/uv/install.sh | sh`

### 2. Verify Installation

Run the tests:

```bash
uv run pytest -v
```

All 22 tests should pass!

### 3. Try the Example

```bash
uv run python examples/profile_example.py
```

You should see a detailed analysis of the music tracks dataset.

### 4. Configure Claude Desktop

Edit your Claude Desktop config file:

**macOS/Linux:** `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

Add:

```json
{
  "mcpServers": {
    "weaver": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/ABSOLUTE/PATH/TO/weaver-mcp",
        "weaver-mcp"
      ]
    }
  }
}
```

**Replace `/ABSOLUTE/PATH/TO/weaver-mcp`** with the actual path!

### 5. Restart Claude Desktop

1. Quit Claude Desktop completely
2. Start it again
3. Look for the 🔨 icon in the input area

### 6. Test in Claude

Try asking:

```
Can you profile the file at /path/to/weaver-mcp/examples/sample_data/music_tracks.csv?
```

Claude will analyze the data and show:
- Record counts and duplicates
- Column statistics
- Suggested blocking keys (like ISRC, artist)
- Data quality warnings

## Understanding the Output

When you profile data, you'll get:

### Summary
- Total records, unique records, duplicates
- Whether data was sampled

### Column Statistics
For each column:
- Data type
- Distinct value count
- Null percentage
- Cardinality ratio (uniqueness)

### Blocking Key Suggestions
Ranked list of columns that would work well as blocking keys:
- **High score (0.7-1.0)**: Excellent blocking key
- **Medium score (0.4-0.6)**: Good blocking key
- **Low score (<0.4)**: Consider combining with other keys

### Data Quality Flags
- ⚠️ Warnings about high null percentages
- ⚠️ Alerts about duplicate rates
- ❌ Errors when no good blocking keys exist

## Try It With Your Own Data

Point Weaver at any CSV or Parquet file:

```
Profile my customer data at /path/to/customers.csv
```

For large files, use sampling:

```
Profile /path/to/large_file.parquet with a sample size of 10000
```

## What's Next?

### Phase 1: Core Debugging Tools

The next phase adds:
1. **analyze_missing_edge** - Debug why entities don't match
2. **visualize_match_path** - Graph match relationships
3. Postgres integration

Check `ROADMAP.md` for details!

### Want to Contribute?

1. Pick a tool from the roadmap
2. Implement in `src/weaver/tools/`
3. Add tests
4. Submit a PR!

## Common Issues

### "Command not found: uv"

Install uv:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Tests fail on import

Make sure you're in the project directory and dependencies are installed:
```bash
cd weaver-mcp
uv sync --extra dev
```

### Claude Desktop doesn't show tools

1. Verify config file path and syntax
2. Use absolute paths (not relative like `~/`)
3. Check Claude Desktop logs
4. Completely quit and restart Claude Desktop

### Permission errors

On macOS/Linux, you may need to make the script executable:
```bash
chmod +x src/weaver/server.py
```

## Resources

- **README.md** - Main documentation
- **QUICKSTART.md** - Detailed setup guide
- **ROADMAP.md** - Development phases and plans
- **PHASE0_SUMMARY.md** - What we built in Phase 0

## Getting Help

1. Check the documentation files
2. Run example scripts to verify setup
3. Open an issue on GitHub
4. Review test files to understand usage

---

## Quick Command Reference

```bash
# Install dependencies
uv sync

# Run tests
uv run pytest

# Run example
uv run python examples/profile_example.py

# Run MCP server manually
uv run weaver-mcp

# Install in development mode
uv pip install -e .
```

## File Locations

- **Source code:** `src/weaver/`
- **Tests:** `tests/`
- **Examples:** `examples/`
- **Sample data:** `examples/sample_data/`
- **Config:** `pyproject.toml`

---

**Ready to build Phase 1?** Check out `ROADMAP.md` for the next tools to implement!

Happy Entity Resolution! 🎉
