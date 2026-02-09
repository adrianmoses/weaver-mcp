"""Weaver MCP Server - Data Unification And Entity Resolution."""

from typing import Annotated
from fastmcp import FastMCP

from weaver.tools.profiling import (
    profile_data_source as _profile_data_source,
    profile_attribute_distribution as _profile_attribute_distribution,
)
from weaver.tools.ingestion import (
    ingest_source as _ingest_source,
    list_sources as _list_sources,
)
from weaver.db.schema_alignment import analyze_schema_alignment as _analyze_schema_alignment

mcp = FastMCP("weaver")


@mcp.tool
async def profile_data_source(
    source_path: Annotated[str, "Path to CSV or Parquet file to profile"],
    sample_size: Annotated[int | None, "Limit analysis to N rows for large files"] = None,
) -> str:
    """
    Analyze data quality metrics for a CSV or Parquet file.

    Returns comprehensive statistics including record counts,
    column-level analysis (nulls, cardinality, types), and
    suggested blocking key candidates for Entity Resolution.
    """
    return await _profile_data_source(source_path, sample_size)


@mcp.tool
async def ingest_source(
    source_path: Annotated[str, "Path to CSV or Parquet file"],
    alias: Annotated[str, "Unique alias for this source (lowercase, alphanumeric with underscores)"],
    metadata: Annotated[dict | None, "Optional metadata tags for this source"] = None,
    sample_size: Annotated[int | None, "Limit rows for large files"] = None,
) -> str:
    """
    Register a data source with an alias for use in subsequent operations.

    Creates a view in the session that can be referenced by other tools.
    The alias must be a valid SQL identifier (start with lowercase letter,
    contain only lowercase letters, numbers, and underscores).
    """
    return await _ingest_source(source_path, alias, metadata, sample_size)


@mcp.tool
async def list_sources() -> str:
    """
    List all registered data sources in the current session.

    Returns information about each source including row counts,
    column names, and registration metadata.
    """
    return await _list_sources()


@mcp.tool
async def analyze_schema_alignment(
    source_aliases: Annotated[list[str], "List of registered source aliases to compare"],
    similarity_threshold: Annotated[float, "Minimum similarity score for fuzzy matching (0-1)"] = 0.7,
) -> str:
    """
    Compare schemas across multiple registered sources.

    Identifies matching columns using exact and fuzzy matching,
    suggests canonical column mappings, and detects type conflicts.
    Useful for understanding how different data sources relate
    before entity resolution.
    """
    return await _analyze_schema_alignment(source_aliases, similarity_threshold)


@mcp.tool
async def profile_attribute_distribution(
    source_alias: Annotated[str, "Alias of a registered data source"],
    column: Annotated[str, "Column name to analyze"],
    top_n: Annotated[int, "Number of top values to return"] = 20,
    include_patterns: Annotated[bool, "Detect data patterns like email, phone"] = True,
) -> str:
    """
    Deep dive into column value distributions for a registered source.

    Returns frequency distribution, statistics (numeric or string),
    and pattern detection for common formats like email, phone, SSN.
    """
    return await _profile_attribute_distribution(source_alias, column, top_n, include_patterns)


def run():
    """Entry point for the weaver-mcp command."""
    mcp.run()


if __name__ == "__main__":
    run()
