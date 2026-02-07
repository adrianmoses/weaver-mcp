# Weaver MCP

MCP server for **Data Unification & Entity Resolution**. Transform heterogeneous data sources into unified, deduplicated golden records.

## Overview

Weaver provides a complete entity resolution pipeline as MCP tools, letting Claude (or any MCP client) orchestrate:

- **Profile data sources** - Understand data quality, nulls, cardinality, and schema alignment
- **Generate candidate pairs** - Efficient blocking to avoid O(n²) comparisons
- **Score matches** - Configurable matching rules with explainability
- **Resolve entities** - Graph-based clustering into unified entities
- **Build golden records** - Survivorship rules with full provenance
- **Analyze results** - LLM-powered insights and anomaly detection

## Architecture

```
Sources (CSV/Parquet/JSON)
        │
        ▼
  ┌─────────────┐
  │  1. Ingest   │  ← Schema detection, normalization, profiling
  │  & Profile   │
  └──────┬──────┘
         ▼
  ┌─────────────┐
  │ 2. Blocking  │  ← Candidate pair generation
  └──────┬──────┘
         ▼
  ┌─────────────┐
  │ 3. Matching  │  ← Pairwise scoring with explainability
  └──────┬──────┘
         ▼
  ┌─────────────┐
  │ 4. Resolve   │  ← Graph clustering into entities
  └──────┬──────┘
         ▼
  ┌─────────────┐
  │ 5. Golden    │  ← Survivorship rules, provenance
  │   Record     │
  └──────┬──────┘
         ▼
  ┌─────────────┐
  │ 6. Insights  │  ← LLM-powered analysis, reports
  └─────────────┘
```

Claude orchestrates these components via MCP, enabling both:
- **Automated pipelines** - End-to-end unification with minimal intervention
- **Interactive debugging** - Ask questions like "why don't these records match?"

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

Add to your `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS):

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

Restart Claude Desktop. You should see Weaver tools available.

### Using with Claude Code

Works with any MCP-compatible client. Check your tool's documentation for MCP server configuration.

## Available Tools

### Phase 0: Profiling (Complete)

| Tool | Description |
|------|-------------|
| `profile_data_source` | Analyze CSV/Parquet for quality metrics and blocking key candidates |

### Phase 1: Multi-Source Support (In Progress)

| Tool | Description |
|------|-------------|
| `ingest_source` | Register a data source with alias and metadata |
| `list_sources` | List all registered sources in the session |
| `analyze_schema_alignment` | Compare schemas across sources, suggest mappings |
| `profile_attribute_distribution` | Deep dive into column value distributions |

### Phase 2: Blocking

| Tool | Description |
|------|-------------|
| `suggest_blocking_keys` | Recommend blocking strategies (exact, phonetic, n-gram) |
| `generate_candidate_pairs` | Execute blocking, return pairs with statistics |
| `evaluate_blocking_coverage` | Estimate recall using gold standard sample |

### Phase 3: Matching

| Tool | Description |
|------|-------------|
| `configure_matching_rules` | Define weighted comparisons per field |
| `score_candidate_pairs` | Batch scoring with threshold filtering |
| `explain_match_score` | Detailed breakdown for a specific pair |

### Phase 4: Resolution

| Tool | Description |
|------|-------------|
| `resolve_entities` | Graph clustering (connected components, Louvain) |
| `inspect_cluster` | View all records and match edges in a cluster |
| `split_cluster` | Human-in-the-loop: break apart a bad cluster |
| `merge_clusters` | Human-in-the-loop: combine related clusters |
| `visualize_match_graph` | Return nodes/edges as JSON for rendering |

### Phase 5: Golden Records

| Tool | Description |
|------|-------------|
| `configure_survivorship_rules` | Define field-level merge strategies |
| `build_golden_records` | Apply rules, output as Parquet |
| `audit_golden_record` | Show provenance: which source contributed what |

### Phase 6: Analytics

| Tool | Description |
|------|-------------|
| `summarize_unification` | Pipeline statistics (sources, records, entities) |
| `detect_anomalies` | Flag suspicious patterns in data or matches |
| `query_unified_data` | Natural language to SQL via Claude |
| `generate_report` | Structured data quality report |

## Example Usage

### Profile a Data Source

```
Can you profile the data in examples/sample_data/music_tracks.csv?
```

Returns:
- Record counts and duplicate statistics
- Column-level analysis (types, nulls, cardinality)
- Suggested blocking key candidates ranked by suitability
- Data quality flags and warnings

### Blocking Key Scoring

Blocking keys partition records into groups before comparison. Good keys balance selectivity (not too broad) with coverage (not too narrow).

| Cardinality Ratio | Score | Interpretation |
|-------------------|-------|----------------|
| 0.01 - 0.50 | `cardinality × 2` (max 1.0) | Ideal range |
| > 0.50 | 0.30 | Too unique - use prefixes or n-grams |
| < 0.01 | excluded | Too few distinct values |

Columns with >20% null values are excluded.

## Project Structure

```
weaver-mcp/
├── src/weaver/
│   ├── server.py           # MCP server entry point
│   ├── state.py            # Session state management (Phase 1+)
│   ├── tools/
│   │   ├── profiling.py    # Data profiling tools
│   │   ├── blocking.py     # Blocking tools (Phase 2+)
│   │   ├── matching.py     # Matching tools (Phase 3+)
│   │   └── ...
│   ├── db/
│   │   └── duckdb.py       # DuckDB analytical queries
│   ├── blocking/           # Blocking strategies (Phase 2+)
│   ├── matching/           # Matching engine (Phase 3+)
│   ├── graph/              # Graph clustering (Phase 4+)
│   ├── golden/             # Golden record builder (Phase 5+)
│   ├── analytics/          # Insights engine (Phase 6+)
│   └── schemas/
│       └── tool_inputs.py  # Pydantic validation
├── examples/
│   └── sample_data/        # Test datasets
├── tests/                  # Test suite
└── pyproject.toml
```

## Current Status

**Phase 0: Foundation** - Complete
- `profile_data_source` tool working
- DuckDB integration for CSV/Parquet
- Blocking key candidate suggestions

**Phase 1: Multi-Source Support** - In Progress
- Session state management
- Schema alignment across sources

See [ROADMAP.md](ROADMAP.md) for the full 6-phase development plan.

## Development

### Running Tests

```bash
uv run pytest
```

### Adding New Tools

1. Implement the tool function in `src/weaver/tools/`
2. Add Pydantic input model in `src/weaver/schemas/tool_inputs.py`
3. Register tool in `src/weaver/server.py` (`list_tools()` and `call_tool()`)
4. Add tests in `tests/`
5. Update this README

## Design Principles

1. **Data over code** - Return structured JSON, let agents/tools render
2. **Composable tools** - Each tool does one thing well
3. **Developer-first** - Optimize for terminal/notebook workflows
4. **Performance-aware** - Sample when possible, document tradeoffs
5. **Explainability** - Every match decision can be traced and understood

## Contributing

Contributions welcome! Please open an issue to discuss major changes.

## License

MIT
