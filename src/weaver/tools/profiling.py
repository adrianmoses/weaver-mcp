"""Data profiling tools for Entity Resolution."""

import json
from weaver.db.duckdb import profile_file, suggest_blocking_keys


async def profile_data_source(source_path: str, sample_size: int | None = None) -> str:
    """
    Profile a CSV or Parquet file to understand data quality.
    
    Returns comprehensive metrics including:
    - Record counts and duplicates
    - Column-level statistics (nulls, cardinality, types)
    - Suggested blocking key candidates
    """
    try:
        # Run the profiling
        profile_data = profile_file(source_path, sample_size)
        
        # Get blocking key suggestions
        blocking_suggestions = suggest_blocking_keys(profile_data)
        
        # Build comprehensive report
        report = {
            "summary": {
                "file": profile_data["file_path"],
                "total_records": profile_data["total_records"],
                "unique_records": profile_data["unique_records"],
                "duplicate_records": profile_data["duplicate_records"],
                "duplicate_percentage": round(
                    (profile_data["duplicate_records"] / profile_data["total_records"] * 100)
                    if profile_data["total_records"] > 0 else 0,
                    2
                ),
                "sampled": profile_data["sampled"],
                "sample_size": profile_data["sample_size"]
            },
            "columns": profile_data["columns"],
            "blocking_key_suggestions": blocking_suggestions,
            "data_quality_flags": []
        }
        
        # Add data quality flags
        flags = []
        
        # Check for high null percentages
        high_null_cols = [
            col["name"] for col in profile_data["columns"]
            if col["null_percentage"] > 50
        ]
        if high_null_cols:
            flags.append({
                "severity": "warning",
                "message": f"High null percentages (>50%) in columns: {', '.join(high_null_cols)}"
            })
        
        # Check for duplicate records
        if report["summary"]["duplicate_percentage"] > 10:
            flags.append({
                "severity": "warning",
                "message": f"High duplicate rate: {report['summary']['duplicate_percentage']}% of records are duplicates"
            })
        
        # Check for no good blocking keys
        if not blocking_suggestions:
            flags.append({
                "severity": "error",
                "message": "No suitable blocking key candidates found. "
                          "Consider adding columns with medium cardinality."
            })
        
        report["data_quality_flags"] = flags
        
        return json.dumps(report, indent=2)
        
    except Exception as e:
        return json.dumps({
            "error": str(e),
            "source_path": source_path
        }, indent=2)
