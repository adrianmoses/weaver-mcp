"""Weaver MCP Server - Entity Resolution debugging and analysis."""

from typing import Annotated
from fastmcp import FastMCP

from weaver.tools.profiling import profile_data_source as _profile_data_source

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


def run():
    """Entry point for the weaver-mcp command."""
    mcp.run()


if __name__ == "__main__":
    run()
