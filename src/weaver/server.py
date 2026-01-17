"""Weaver MCP Server - Entity Resolution debugging and analysis."""

import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from weaver.tools.profiling import profile_data_source

app = Server("weaver")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available Entity Resolution analysis tools."""
    return [
        Tool(
            name="profile_data_source",
            description=(
                "Analyze data quality metrics for a CSV or Parquet file. "
                "Returns comprehensive statistics including record counts, "
                "column-level analysis (nulls, cardinality, types), and "
                "suggested blocking key candidates for Entity Resolution."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "source_path": {
                        "type": "string",
                        "description": "Path to CSV or Parquet file to profile"
                    },
                    "sample_size": {
                        "type": "integer",
                        "description": "Optional: Limit analysis to N rows for large files",
                        "minimum": 1
                    }
                },
                "required": ["source_path"]
            }
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Execute the requested tool."""
    if name == "profile_data_source":
        result = await profile_data_source(
            arguments["source_path"],
            arguments.get("sample_size")
        )
        return [TextContent(type="text", text=result)]
    
    raise ValueError(f"Unknown tool: {name}")


async def main():
    """Run the MCP server."""
    async with stdio_server() as streams:
        await app.run(
            streams[0],
            streams[1],
            app.create_initialization_options()
        )


def run():
    """Entry point for the weaver-mcp command."""
    asyncio.run(main())


if __name__ == "__main__":
    run()
