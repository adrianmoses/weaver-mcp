Technical Architecture: Data Unification & Resolution Agent
Component 1: Data Ingestion & Profiling (✅ Partially exists)
What it does: Accepts heterogeneous data sources, normalizes schemas, and profiles data quality.
Extends your existing profile_data_source tool with:

Multi-source ingestion (CSV, Parquet, JSON, database connections, API endpoints)
Schema detection and alignment — mapping columns across sources that represent the same concept (e.g., company_name vs org vs business_entity)
Data quality scoring per source (completeness, consistency, freshness)
Automatic type coercion and normalization (dates, phone numbers, addresses, etc.)

Tech: DuckDB (already in Weaver), Polars for transforms, Pydantic for schema validation.

Component 2: Blocking & Candidate Generation
What it does: Efficiently narrows the comparison space so you're not doing O(n²) pairwise comparisons.
Tools to expose:

suggest_blocking_keys — analyzes profiled data and recommends blocking strategies (exact, phonetic, n-gram, LSH)
generate_candidate_pairs — executes blocking and returns candidate pairs with coverage statistics
evaluate_blocking_coverage — samples known matches to estimate how many true pairs the blocking strategy misses

Tech: DuckDB for SQL-based blocking, phonetics library for Soundex/Metaphone, datasketch for MinHash LSH. This is where your SongDNA intuition about blocking tradeoffs becomes the agent's reasoning layer.

Component 3: Matching & Scoring Engine
What it does: Compares candidate pairs using multiple signals and produces a match probability.
Tools to expose:

configure_matching_rules — lets the agent (or user) define weighted comparison functions per field (exact, fuzzy, Jaro-Winkler, cosine on embeddings, numeric distance)
score_candidate_pairs — runs comparisons and returns scored pairs
explain_match_score — for a given pair, breaks down which fields contributed what to the score (critical for debugging and trust)

Tech: rapidfuzz for string similarity, sentence-transformers for embedding-based comparison (good for messy text fields), sklearn for the scoring model if you go ML-based. Store intermediate results in DuckDB.

Component 4: Clustering & Entity Resolution
What it does: Takes scored pairs and resolves them into unified entity clusters.
Tools to expose:

resolve_entities — applies threshold + transitive closure (or connected components) to form entity clusters
inspect_cluster — returns all records in a cluster with their match paths (why they're grouped)
split_cluster / merge_clusters — human-in-the-loop corrections the agent can suggest or execute

Tech: NetworkX for graph-based clustering, DuckDB for storage. This is where analyze_missing_edge and visualize_match_path from your Weaver roadmap fit perfectly.

Component 5: Golden Record Construction
What it does: Once entities are resolved, synthesizes the "best" unified record from all source records.
Tools to expose:

build_golden_record — applies survivorship rules (most recent, most complete, source priority) to produce a single canonical record per entity
audit_golden_record — shows provenance: which source contributed which field value and why

Tech: Rule engine (can be simple Python with configurable YAML rules), DuckDB for the merge queries.

Component 6: Insights & Analytics Agent Layer
What it does: This is the "intelligence" layer that makes it a product, not just a pipeline. The agent reasons over the unified data.
Tools to expose:

summarize_unification — high-level stats: how many sources, records in, unique entities out, duplicate rate, data quality improvement
detect_anomalies — flags suspicious patterns (entity appearing in one source but not others, sudden spikes in duplicates, data quality degradation)
query_unified_data — natural language to SQL over the resolved dataset (text-to-SQL via the LLM)
generate_report — produces a structured data quality/unification report

Tech: The LLM (Claude via API or as the orchestrating agent) handles the reasoning. DuckDB handles the analytical queries. This is where agent autonomy lives — the LLM decides which tools to call and in what order based on the user's question.

Component 7: Orchestration & Agent Loop
What it does: Ties everything together into an autonomous workflow.
Two modes of operation:

Automated pipeline — User provides sources → agent profiles, blocks, matches, resolves, builds golden records, and reports. Minimal human intervention.
Interactive debugging — User asks questions ("why aren't these two records matched?", "show me the worst quality source") and the agent calls the appropriate tools.

Architecture decision: Since Weaver is already an MCP server, you have two options:

MCP-native: Keep it as tools that Claude (or another LLM) orchestrates. Simplest path, leverages existing infrastructure.
Standalone agent: Build a Plan-and-Execute loop (your "pea" concept) that calls Weaver tools internally and exposes a higher-level API. Better for B2B productization since it's self-contained.

For the prototype, I'd recommend MCP-native — let Claude be the orchestrator, and focus your energy on making the tools excellent. You can extract into a standalone agent later.

Data Flow Summary
Sources (CSV/JSON/DB/API)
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
  │ 6. Insights  │  ← LLM-powered analysis, anomalies, reports
  └──────┬──────┘
         ▼
  ┌─────────────┐
  │ 7. Agent     │  ← Orchestrates all of the above
  │   Loop       │
  └─────────────┘

