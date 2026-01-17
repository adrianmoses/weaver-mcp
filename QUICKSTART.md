# Quick Start Guide

Get Weaver MCP running in 5 minutes!

## Prerequisites

- Python 3.11 or higher
- [uv](https://github.com/astral-sh/uv) installed (`curl -LsSf https://astral.sh/uv/install.sh | sh`)

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/weaver-mcp.git
cd weaver-mcp

# Install dependencies
uv sync

# Optional: Install dev dependencies for testing
uv sync --extra dev
```

## Test the Installation

```bash
# Run tests to verify everything works
uv run pytest

# All tests should pass!
```

## Configure with Claude Desktop

### macOS / Linux

Edit `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "weaver": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/absolute/path/to/weaver-mcp",
        "weaver-mcp"
      ]
    }
  }
}
```

**Important:** Replace `/absolute/path/to/weaver-mcp` with the actual path on your system!

### Windows

Edit `%APPDATA%\Claude\claude_desktop_config.json` with similar configuration.

## Restart Claude Desktop

After editing the config:
1. Quit Claude Desktop completely
2. Restart Claude Desktop
3. You should see a 🔨 icon in the input area indicating MCP tools are available

## Try It Out!

In Claude Desktop, try:

```
Can you profile the file at /absolute/path/to/weaver-mcp/examples/sample_data/music_tracks.csv?
```

You should see a detailed analysis including:
- Record counts and duplicates
- Column statistics (nulls, cardinality)
- Suggested blocking keys
- Data quality warnings

## Example Output

Claude will show you something like:

```
I analyzed your music tracks data:

**Summary:**
- 15 total records
- 15 unique records (no exact duplicates)
- 7 columns analyzed

**Blocking Key Suggestions:**
1. isrc (score: 0.54) - Good cardinality with some nulls
2. artist (score: 0.40) - Medium cardinality
3. year (score: 0.27) - Lower cardinality but useful

**Data Quality Flags:**
⚠️ High null percentages (>50%) in column: isrc
```

## Next Steps

Now that Weaver is working:

1. **Try your own data** - Point it at your CSV/Parquet files
2. **Explore the roadmap** - Check ROADMAP.md for upcoming features
3. **Contribute** - Phase 1 tools are coming soon!

## Troubleshooting

### "Command not found: weaver-mcp"

Make sure you're using `uv run` or have activated the virtual environment:

```bash
# Option 1: Use uv run
uv run weaver-mcp

# Option 2: Activate venv
source .venv/bin/activate  # macOS/Linux
# or
.venv\Scripts\activate  # Windows
weaver-mcp
```

### Claude Desktop doesn't show tools

1. Verify the config file path is correct
2. Check that the absolute path in the config is correct
3. Look at Claude Desktop logs: `~/Library/Logs/Claude/` (macOS)
4. Restart Claude Desktop completely

### Tests fail

```bash
# Make sure dev dependencies are installed
uv sync --extra dev

# Try running a single test
uv run pytest tests/test_profiling.py::test_profile_data_source_basic -v
```

## Getting Help

- Open an issue on GitHub
- Check the main README.md for detailed documentation
- Review the ROADMAP.md for planned features
