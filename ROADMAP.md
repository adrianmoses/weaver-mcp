# Weaver MCP Roadmap

## Overview

Weaver is an MCP server for **Data Unification & Entity Resolution**. It provides a complete pipeline from raw data sources to unified golden records, with tools for profiling, blocking, matching, clustering, and analytics.

## Architecture

Weaver implements a 7-component architecture (see `architecture.md` for details):

1. **Data Ingestion & Profiling** - Schema detection, normalization, quality scoring
2. **Blocking & Candidate Generation** - Efficient pair generation without O(n²) comparisons
3. **Matching & Scoring** - Pairwise comparison with explainability
4. **Clustering & Resolution** - Graph-based entity clustering
5. **Golden Record Construction** - Survivorship rules and provenance
6. **Insights & Analytics** - LLM-powered analysis and reporting
7. **Orchestration** - Claude orchestrates tools via MCP

## Development Phases

### Phase 0: Foundation ✅
**Status:** Complete

- [x] Project scaffolding with uv
- [x] Basic MCP server setup
- [x] `profile_data_source` - CSV/Parquet profiling with DuckDB
- [x] Blocking key candidate suggestions
- [x] Example data files for testing

---

### Phase 1: Enhanced Profiling & Multi-Source Support
**Status:** Next up

**Goal:** Support multiple data sources in a session with schema alignment.

#### Tools
| Tool | Description |
|------|-------------|
| `ingest_source` | Register a data source with alias and metadata |
| `list_sources` | List all registered sources in the session |
| `analyze_schema_alignment` | Compare schemas across sources, suggest mappings |
| `profile_attribute_distribution` | Deep dive into column value distributions |

#### Infrastructure
- Add `src/weaver/state.py` for session state management
- DuckDB in-memory tables for registered sources
- Schema mapping utilities

#### Dependencies
```toml
polars>=0.20.0  # Data transforms and normalization
```

---

### Phase 2: Blocking & Candidate Generation
**Goal:** Generate candidate pairs efficiently using multiple blocking strategies.

#### Tools
| Tool | Description |
|------|-------------|
| `suggest_blocking_keys` | Enhanced with phonetic/n-gram/LSH strategies |
| `generate_candidate_pairs` | Execute blocking, return pairs with stats |
| `evaluate_blocking_coverage` | Estimate recall using gold standard sample |

#### Infrastructure
- Add `src/weaver/blocking/` module
- Phonetic encoding (Soundex, Metaphone)
- N-gram tokenization utilities

#### Dependencies
```toml
phonetics>=1.0.5  # Soundex/Metaphone encoding
```

---

### Phase 3: Matching & Scoring Engine
**Goal:** Compare candidate pairs with configurable matching rules.

#### Tools
| Tool | Description |
|------|-------------|
| `configure_matching_rules` | Define weighted comparisons per field |
| `score_candidate_pairs` | Batch scoring with threshold filtering |
| `explain_match_score` | Detailed breakdown for a specific pair |

#### Infrastructure
- Add `src/weaver/matching/` module
- String similarity functions (Jaro-Winkler, Levenshtein, cosine)
- Numeric and date comparison utilities
- Rule configuration storage

#### Dependencies
```toml
rapidfuzz>=3.6.0  # Fast string similarity
```

---

### Phase 4: Clustering & Entity Resolution
**Goal:** Resolve scored pairs into unified entity clusters.

#### Tools
| Tool | Description |
|------|-------------|
| `resolve_entities` | Graph clustering (connected components, Louvain) |
| `inspect_cluster` | View all records and match edges in a cluster |
| `split_cluster` | Human-in-the-loop: break apart a bad cluster |
| `merge_clusters` | Human-in-the-loop: combine related clusters |
| `visualize_match_graph` | Return nodes/edges as JSON for rendering |

#### Infrastructure
- Add `src/weaver/graph/` module
- Graph construction from scored pairs
- Clustering algorithms
- Graph traversal utilities

#### Dependencies
```toml
networkx>=3.2.0  # Graph algorithms
```

---

### Phase 5: Golden Record Construction
**Goal:** Build canonical records from resolved entity clusters.

#### Tools
| Tool | Description |
|------|-------------|
| `configure_survivorship_rules` | Define field-level merge strategies |
| `build_golden_records` | Apply rules, output as Parquet |
| `audit_golden_record` | Show provenance: which source contributed what |

#### Infrastructure
- Add `src/weaver/golden/` module
- Survivorship rule engine (most recent, most complete, source priority)
- Provenance tracking
- Parquet output utilities

---

### Phase 6: Insights & Analytics
**Goal:** LLM-powered analysis and reporting over unified data.

#### Tools
| Tool | Description |
|------|-------------|
| `summarize_unification` | Pipeline statistics (sources, records, entities, quality) |
| `detect_anomalies` | Flag suspicious patterns in data or matches |
| `query_unified_data` | Natural language to SQL via Claude |
| `generate_report` | Structured data quality report |

#### Infrastructure
- Add `src/weaver/analytics/` module
- Statistical aggregation utilities
- Anomaly detection heuristics
- Report templating

#### Optional Dependencies
```toml
sentence-transformers>=2.3.0  # Semantic similarity (optional)
datasketch>=1.6.0             # MinHash LSH (optional)
```

---

## Tool Inventory Summary

| Phase | Component | Tools |
|-------|-----------|-------|
| 0 | Profiling | `profile_data_source` |
| 1 | Ingestion | `ingest_source`, `list_sources`, `analyze_schema_alignment`, `profile_attribute_distribution` |
| 2 | Blocking | `suggest_blocking_keys`, `generate_candidate_pairs`, `evaluate_blocking_coverage` |
| 3 | Matching | `configure_matching_rules`, `score_candidate_pairs`, `explain_match_score` |
| 4 | Resolution | `resolve_entities`, `inspect_cluster`, `split_cluster`, `merge_clusters`, `visualize_match_graph` |
| 5 | Golden Records | `configure_survivorship_rules`, `build_golden_records`, `audit_golden_record` |
| 6 | Analytics | `summarize_unification`, `detect_anomalies`, `query_unified_data`, `generate_report` |

**Total:** 22 tools across 6 phases

---

## Key Architectural Decisions

1. **MCP-native orchestration** - Claude orchestrates tools; no standalone agent initially
2. **DuckDB for everything** - In-memory tables for session data, no Postgres required
3. **Parquet outputs** - Persistent results (golden records, clusters) saved as files
4. **Incremental dependencies** - Add libraries only when implementing each phase
5. **Backward compatible** - Existing `profile_data_source` remains unchanged

---

## Success Criteria by Phase

| Phase | Criteria |
|-------|----------|
| 1 | Can register multiple sources and see schema alignment suggestions |
| 2 | Can generate candidate pairs with coverage estimates |
| 3 | Can score pairs and explain individual match decisions |
| 4 | Can resolve entities and visualize the match graph |
| 5 | Can build golden records with full provenance |
| 6 | Can generate summary reports and query unified data |
