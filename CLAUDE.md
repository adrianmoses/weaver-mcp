# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Weaver is an MCP (Model Context Protocol) server for **Data Unification & Entity Resolution**. It provides a complete pipeline from raw data sources to unified golden records, with tools for profiling, blocking, matching, clustering, and analytics.

**Current Status:** Phase 0 complete - Core profiling functionality implemented
**Next Phase:** Phase 1 - Multi-source support and schema alignment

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

Weaver implements a 7-component architecture for data unification:

1. **Data Ingestion & Profiling** - Schema detection, normalization, quality scoring
2. **Blocking & Candidate Generation** - Efficient pair generation without O(n²) comparisons
3. **Matching & Scoring** - Pairwise comparison with explainability
4. **Clustering & Resolution** - Graph-based entity clustering
5. **Golden Record Construction** - Survivorship rules and provenance
6. **Insights & Analytics** - LLM-powered analysis and reporting
7. **Orchestration** - Claude orchestrates tools via MCP (MCP-native approach)

See `architecture.md` for the full technical design.

### Core Components

**MCP Server** (`server.py`)
- Entry point using FastMCP
- Tools registered via `@mcp.tool` decorator
- Type hints + `Annotated` provide parameter descriptions
- Docstrings become tool descriptions for the LLM

**Tool Layer** (`tools/`)
- `profiling.py` - Data profiling (Phase 0)
- `blocking.py` - Blocking tools (Phase 2+)
- `matching.py` - Matching tools (Phase 3+)
- Returns JSON-formatted results
- Async functions for non-blocking operations

**Component Modules** (Phase 1+)
- `blocking/` - Blocking strategies (phonetic, n-gram, LSH)
- `matching/` - Similarity functions and scoring engine
- `graph/` - Graph construction and clustering algorithms
- `golden/` - Survivorship rules and provenance tracking
- `analytics/` - Statistical analysis and reporting

**Database Layer** (`db/duckdb.py`)
- DuckDB for analytical queries on CSV/Parquet files
- In-memory tables for session state
- No external database required

**State Management** (`state.py`, Phase 1+)
- Session state for registered data sources
- DuckDB in-memory storage
- Schema mappings and configurations

**Input Validation** (`schemas/tool_inputs.py`)
- Pydantic models for type safety

### Data Flow

1. Claude Desktop/Code calls MCP server with tool request
2. FastMCP automatically routes to the decorated tool function
3. Tool uses DuckDB for analysis and session state
4. Tool returns structured JSON for agent rendering
5. Persistent outputs (golden records, clusters) saved as Parquet files

### Design Principles

1. **Data over code** - Return structured JSON, let agents/tools render how they want
2. **Composable tools** - Each tool does one thing well
3. **Developer-first** - Optimize for terminal/notebook workflows
4. **Performance-aware** - Sample when possible, document tradeoffs clearly
5. **Explainability** - Every match decision can be traced and understood
6. **Incremental complexity** - Add dependencies only when needed per phase

### Key Technical Decisions

**Why DuckDB?**
- Zero-copy access to CSV/Parquet files
- In-memory tables for session state (no external DB needed)
- Fast analytics without loading data into memory
- Perfect for sampling large datasets

**Why Async?**
- ER queries can be slow (graph traversals, large joins)
- Non-blocking I/O keeps MCP responsive

**Why JSON Outputs?**
- Maximally composable between tools
- Agents can render as needed (tables, graphs, ASCII)
- Future-proof for different MCP clients

**Why Parquet for Persistence?**
- Efficient columnar storage for resolved entities and golden records
- Self-describing schema
- Easy to query with DuckDB later

## Adding New Tools

When implementing new tools:

1. **Implement tool function** in appropriate `src/weaver/tools/` file
   - Make it async
   - Return structured JSON via `json.dumps()`
   - Include error handling with try/except

2. **Register in `server.py`** with `@mcp.tool` decorator:
   ```python
   from typing import Annotated
   from weaver.tools.example import my_tool_impl as _my_tool_impl

   @mcp.tool
   async def my_tool(
       required_param: Annotated[str, "Description of the parameter"],
       optional_param: Annotated[int | None, "Optional parameter description"] = None,
   ) -> str:
       """
       Tool description that the LLM will see.

       Provide detailed context about what this tool does.
       """
       return await _my_tool_impl(required_param, optional_param)
   ```

3. **Write tests** in `tests/test_<toolname>.py`

4. **Update documentation** in README.md

### FastMCP Patterns

FastMCP generates MCP schemas automatically from Python type hints:

- **`Annotated[type, "description"]`** - Parameter descriptions for the LLM
- **Docstrings** - Become the tool's description
- **Type hints** - Generate JSON schema (str, int, list[str], etc.)
- **Default values** - Mark parameters as optional

### Example Patterns by Component

**Profiling Tool (Phase 0-1)**
```python
# tools/profiling.py
async def profile_attribute_distribution(source_alias: str, column: str) -> str:
    try:
        # Query DuckDB for distribution stats
        result = {"column": column, "distribution": {...}}
        return json.dumps(result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)
```

**Blocking Tool (Phase 2)**
```python
# tools/blocking.py
async def generate_candidate_pairs(
    source_aliases: list[str],
    blocking_keys: list[str],
    strategy: str = "exact"  # exact, phonetic, ngram
) -> str:
    try:
        # Use blocking module to generate pairs
        pairs = blocking.generate_pairs(...)
        result = {"pairs_count": len(pairs), "coverage_estimate": 0.95}
        return json.dumps(result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)
```

**Matching Tool (Phase 3)**
```python
# tools/matching.py
async def explain_match_score(record_id_1: str, record_id_2: str) -> str:
    try:
        # Break down score by field
        breakdown = matching.explain_pair(record_id_1, record_id_2)
        result = {
            "total_score": 0.87,
            "field_scores": breakdown,
            "decision": "match"
        }
        return json.dumps(result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)
```

**Resolution Tool (Phase 4)**
```python
# tools/resolution.py
async def inspect_cluster(cluster_id: str) -> str:
    try:
        # Get cluster members and edges
        members = graph.get_cluster_members(cluster_id)
        edges = graph.get_cluster_edges(cluster_id)
        result = {
            "cluster_id": cluster_id,
            "member_count": len(members),
            "members": members,
            "edges": edges
        }
        return json.dumps(result, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, indent=2)
```

## Module Structure by Phase

### Phase 1: Multi-Source Support
```
src/weaver/
├── state.py              # Session state management
└── tools/
    └── profiling.py      # Add: ingest_source, list_sources, analyze_schema_alignment
```

### Phase 2: Blocking
```
src/weaver/
├── blocking/
│   ├── __init__.py
│   ├── strategies.py     # Exact, phonetic, n-gram blocking
│   └── phonetics.py      # Soundex, Metaphone wrappers
└── tools/
    └── blocking.py       # generate_candidate_pairs, evaluate_blocking_coverage
```

### Phase 3: Matching
```
src/weaver/
├── matching/
│   ├── __init__.py
│   ├── similarity.py     # String similarity functions
│   ├── comparators.py    # Field-level comparators
│   └── scorer.py         # Weighted scoring engine
└── tools/
    └── matching.py       # configure_matching_rules, score_candidate_pairs
```

### Phase 4: Resolution
```
src/weaver/
├── graph/
│   ├── __init__.py
│   ├── builder.py        # Graph construction from scored pairs
│   └── clustering.py     # Connected components, Louvain
└── tools/
    └── resolution.py     # resolve_entities, inspect_cluster, split/merge
```

### Phase 5: Golden Records
```
src/weaver/
├── golden/
│   ├── __init__.py
│   ├── survivorship.py   # Merge strategies
│   └── provenance.py     # Field-level source tracking
└── tools/
    └── golden.py         # build_golden_records, audit_golden_record
```

### Phase 6: Analytics
```
src/weaver/
├── analytics/
│   ├── __init__.py
│   ├── statistics.py     # Aggregation utilities
│   └── anomalies.py      # Pattern detection
└── tools/
    └── analytics.py      # summarize_unification, detect_anomalies
```

## Dependencies by Phase

Add dependencies incrementally as each phase is implemented:

```toml
# Phase 0 (current)
fastmcp = ">=2.0.0,<3"
duckdb = "..."
pydantic = "..."

# Phase 1
polars = ">=0.20.0"

# Phase 2
phonetics = ">=1.0.5"

# Phase 3
rapidfuzz = ">=3.6.0"

# Phase 4
networkx = ">=3.2.0"

# Phase 6 (optional)
sentence-transformers = ">=2.3.0"  # Semantic similarity
datasketch = ">=1.6.0"             # MinHash LSH
```

## Testing Patterns

### Unit Tests
```python
# tests/test_blocking.py
@pytest.mark.asyncio
async def test_generate_candidate_pairs_exact():
    # Setup test data
    # Call tool
    # Assert expected pairs generated
```

### Multi-Source Fixtures
```python
# tests/conftest.py
@pytest.fixture
def multi_source_session():
    """Fixture with multiple registered data sources."""
    state = SessionState()
    state.register_source("customers_a", "tests/data/customers_a.csv")
    state.register_source("customers_b", "tests/data/customers_b.csv")
    return state
```

### Integration Tests
```python
# tests/test_pipeline_integration.py
@pytest.mark.asyncio
async def test_full_pipeline():
    """Test profiling -> blocking -> matching -> resolution."""
    # Register sources
    # Generate pairs
    # Score pairs
    # Resolve entities
    # Assert golden records created
```

## Data Persistence Strategy

- **Session data** - DuckDB in-memory tables (registered sources, configurations)
- **Intermediate results** - DuckDB in-memory (candidate pairs, scored pairs)
- **Persistent outputs** - Parquet files:
  - `clusters.parquet` - Resolved entity clusters
  - `golden_records.parquet` - Final unified records
  - `provenance.parquet` - Field-level source tracking

## File Structure

```
weaver-mcp/
├── src/weaver/
│   ├── server.py           # MCP server entry point
│   ├── state.py            # Session state (Phase 1+)
│   ├── tools/
│   │   ├── profiling.py    # Data profiling
│   │   ├── blocking.py     # Blocking tools (Phase 2+)
│   │   ├── matching.py     # Matching tools (Phase 3+)
│   │   ├── resolution.py   # Resolution tools (Phase 4+)
│   │   ├── golden.py       # Golden record tools (Phase 5+)
│   │   └── analytics.py    # Analytics tools (Phase 6+)
│   ├── db/
│   │   └── duckdb.py       # DuckDB utilities
│   ├── blocking/           # Blocking strategies (Phase 2+)
│   ├── matching/           # Matching engine (Phase 3+)
│   ├── graph/              # Graph algorithms (Phase 4+)
│   ├── golden/             # Survivorship logic (Phase 5+)
│   ├── analytics/          # Insights engine (Phase 6+)
│   └── schemas/
│       └── tool_inputs.py  # Pydantic validation
├── examples/
│   ├── profile_example.py
│   └── sample_data/
│       └── music_tracks.csv
├── tests/
│   ├── conftest.py         # Shared fixtures
│   ├── test_profiling.py
│   └── data/               # Test datasets
├── architecture.md         # Full technical design
├── ROADMAP.md              # 6-phase development plan
└── pyproject.toml
```

## Current Dependencies

- **fastmcp** - FastMCP framework for MCP servers (decorator-based, automatic schema generation)
- **duckdb** - Fast analytical queries on files
- **pydantic** - Input validation
- **pytest** + **pytest-asyncio** - Testing (dev dependency)

All managed via `uv` - no need for manual pip/venv management.
