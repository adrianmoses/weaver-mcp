"""
Example: Using Weaver profiling tools directly in Python

This shows how to use Weaver's tools programmatically without MCP.
Useful for notebooks, scripts, or custom integrations.
"""

import asyncio
import json
from pathlib import Path
from weaver.tools.profiling import profile_data_source


async def main():
    """Example usage of profile_data_source."""
    
    # Path to sample data
    sample_file = Path(__file__).parent / "sample_data" / "music_tracks.csv"
    
    print("🔍 Profiling music tracks dataset...")
    print(f"📁 File: {sample_file}\n")
    
    # Profile the data
    result_json = await profile_data_source(str(sample_file))
    result = json.loads(result_json)
    
    # Display summary
    summary = result["summary"]
    print("📊 Summary:")
    print(f"  Total records: {summary['total_records']:,}")
    print(f"  Unique records: {summary['unique_records']:,}")
    print(f"  Duplicates: {summary['duplicate_records']} ({summary['duplicate_percentage']}%)")
    print()
    
    # Display column statistics
    print("📋 Column Statistics:")
    for col in result["columns"]:
        print(f"\n  {col['name']} ({col['type']})")
        print(f"    Distinct values: {col['distinct_count']:,}")
        print(f"    Null %: {col['null_percentage']}%")
        print(f"    Cardinality ratio: {col['cardinality_ratio']}")
    print()
    
    # Display blocking key suggestions
    print("🔑 Suggested Blocking Keys:")
    for suggestion in result["blocking_key_suggestions"]:
        print(f"\n  {suggestion['column']} (score: {suggestion['score']})")
        print(f"    {suggestion['rationale']}")
    print()
    
    # Display data quality flags
    if result["data_quality_flags"]:
        print("⚠️  Data Quality Flags:")
        for flag in result["data_quality_flags"]:
            emoji = "❌" if flag["severity"] == "error" else "⚠️"
            print(f"  {emoji} {flag['message']}")
    else:
        print("✅ No data quality issues found!")
    
    print("\n" + "="*60)
    print("💡 Tips:")
    print("  - Use ISRC as primary blocking key (good cardinality)")
    print("  - Consider artist + title for records missing ISRC")
    print("  - Watch out for typos in artist names (Fonzi vs Fonsi)")
    print("="*60)


if __name__ == "__main__":
    asyncio.run(main())
