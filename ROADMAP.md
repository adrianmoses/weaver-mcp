# Weaver MCP Roadmap

## Overview
MCP server for Entity Resolution debugging, data quality analysis, and schema evolution support.

## Development Phases

### Phase 0: Foundation (Week 1-2) ✅
**Goal:** Validate MCP setup and basic tooling works end-to-end

- [x] Project scaffolding with uv
- [x] Basic MCP server setup
- [x] Implement `profile_data_source` as proof of concept
  - DuckDB integration for CSV/Parquet
  - Basic metrics: row count, null percentages, cardinality
- [x] Test with Claude Desktop/Code
- [x] Example data files for testing

**Success criteria:** Can call `profile_data_source` from Claude and get meaningful output

---

### Phase 1: MVP - Core Debugging Tools (Week 3-5)
**Goal:** Address the #1 pain point - understanding why entities don't match

#### Tier 1 Tools

**1. `analyze_missing_edge`**
- Why two entities that should match aren't connected
- Trace blocking key generation
- Compare attribute values between entities
- Identify which matching rules failed and why
- Output: Structured analysis with specific failure reasons

**2. `visualize_match_path`**
- Graph representation of how entities connected
- Show match scores and rules applied for each edge
- Support depth limits (avoid overwhelming output)
- Output: JSON with nodes/edges that agents can render

**3. `profile_data_source` (enhance from Phase 0)**
- Add attribute-level statistics
- Identify potential blocking keys
- Flag obvious data quality issues
- Distribution analysis for key fields

**Infrastructure:**
- [ ] Postgres schema and connection management
- [ ] DuckDB query patterns for analytical workloads
- [ ] JSON output formatting utilities
- [ ] Basic test coverage

**Success criteria:** Can debug real ER scenarios - trace why matches fail, understand cluster formation

---

### Phase 2: Schema Evolution Support (Week 6-8)
**Goal:** Help teams iterate on ontology design based on real data

#### Tier 2 Tools

**4. `suggest_schema_changes`**
- Analyze data patterns in raw sources
- Identify missing discriminative attributes
- Suggest new blocking key candidates
- Flag overly generic attributes
- Output: Ranked suggestions with rationale

**5. `find_blocking_gaps`**
- Sample entity pairs that blocking strategies miss
- Estimate coverage of current blocking approach
- Suggest additional blocking strategies
- Output: Gap analysis with example missed pairs

**6. `compare_clusters`**
- Before/after analysis when tuning matching rules
- Show which entities moved between clusters
- Highlight precision/recall impact
- Output: Diff-style cluster comparison

**Infrastructure:**
- [ ] Schema analysis utilities
- [ ] Sampling strategies for large datasets
- [ ] Cluster comparison algorithms

**Success criteria:** Teams can confidently evolve schemas and blocking strategies with data-driven insights

---

### Phase 3: Predictive Quality & Validation (Week 9-11)
**Goal:** Proactive schema checking and data quality prediction

#### Tier 3 Tools

**7. `estimate_match_impact`**
- Predict how adding a new data source affects precision/recall
- Sample-based impact analysis
- Identify potential duplicate introduction
- Output: Impact forecast with confidence intervals

**8. `validate_ontology`**
- Check schema against ER best practices
- Flag anti-patterns (too many nullables, no unique keys, etc.)
- Suggest improvements for matching effectiveness
- Output: Validation report with actionable fixes

**9. `identify_quality_issues`**
- Systematic data quality checks across sources
- Find suspicious patterns (duplicate source records, impossible values)
- Cross-source consistency checks
- Output: Categorized quality issues with severity

**Infrastructure:**
- [ ] ML-based impact estimation (optional)
- [ ] Schema validation rule engine
- [ ] Quality check framework

**Success criteria:** Catch data quality and schema problems before they impact production ER pipelines

---

## Future Considerations (Beyond v1.0)

### Tool Composition
- [ ] Support piping tool outputs (e.g., `identify_quality_issues` → `visualize_match_path`)
- [ ] Batch operations for analyzing multiple entities/sources

### Performance Optimization
- [ ] Query optimization for 100M+ record datasets
- [ ] Caching strategies for repeated analyses
- [ ] Parallel processing for embarrassingly parallel operations

### Advanced Features
- [ ] Interactive debugging sessions (stateful analysis)
- [ ] Integration with common ER frameworks (Dedupe, Splink)
- [ ] Custom rule validation and testing
- [ ] Performance profiling for ER pipelines

### Distribution
- [ ] PyPI publication
- [ ] Documentation site
- [ ] Tutorial notebooks
- [ ] Video walkthroughs

---

## Design Principles

1. **Data over code** - Return structured JSON, let agents/tools render
2. **Composable tools** - Each tool does one thing well
3. **Developer-first** - Optimize for terminal/notebook workflows
4. **Performance-aware** - Sample when possible, document tradeoffs
5. **Generic backends** - Start with Postgres + CSV/Parquet, expand later

---

## Success Metrics

- **Phase 1:** Can debug missing matches in < 5 minutes
- **Phase 2:** Schema iteration cycle reduced by 50%
- **Phase 3:** Catch 80%+ of data quality issues before production

---

## Open Questions

- [ ] How to handle very large graphs (millions of edges)? Sampling strategy?
- [ ] Should we support other graph backends (Neo4j, etc.) eventually?
- [ ] Authentication/security model for multi-user environments?
- [ ] Telemetry/usage analytics to guide future tool development?
