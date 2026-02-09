"""Data profiling tools for Entity Resolution."""

import json
import re

from weaver.db.duckdb import profile_file, suggest_blocking_keys
from weaver.state import SessionState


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


# Common patterns for pattern detection
PATTERNS = {
    "email": re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'),
    "phone_us": re.compile(r'^[\+]?1?[-.\s]?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}$'),
    "phone_intl": re.compile(r'^\+?[0-9]{1,4}[-.\s]?[0-9]{6,14}$'),
    "zip_us": re.compile(r'^\d{5}(-\d{4})?$'),
    "ssn": re.compile(r'^\d{3}-?\d{2}-?\d{4}$'),
    "uuid": re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$', re.I),
    "date_iso": re.compile(r'^\d{4}-\d{2}-\d{2}$'),
    "url": re.compile(r'^https?://[^\s]+$'),
}


async def profile_attribute_distribution(
    source_alias: str,
    column: str,
    top_n: int = 20,
    include_patterns: bool = True,
) -> str:
    """
    Deep dive into column value distributions for a registered source.

    Args:
        source_alias: Alias of a registered data source
        column: Column name to analyze
        top_n: Number of top values to return (default 20)
        include_patterns: Whether to detect data patterns like email, phone (default True)

    Returns:
        JSON with distribution statistics and pattern analysis
    """
    try:
        state = SessionState()
        source = state.get_source(source_alias)

        if source is None:
            return json.dumps({
                "error": f"Source '{source_alias}' not found",
                "error_type": "source_not_found",
            }, indent=2)

        if column not in source.column_names:
            return json.dumps({
                "error": f"Column '{column}' not found in source '{source_alias}'",
                "error_type": "column_not_found",
                "available_columns": source.column_names,
            }, indent=2)

        conn = state.get_connection()
        col_type = source.column_types.get(column, "VARCHAR")

        # Get value frequency distribution
        freq_query = f"""
            SELECT "{column}" as value, COUNT(*) as count
            FROM {source_alias}
            GROUP BY "{column}"
            ORDER BY count DESC
            LIMIT {top_n}
        """
        top_values_result = conn.execute(freq_query).fetchall()
        top_values = [
            {"value": str(row[0]) if row[0] is not None else None, "count": row[1]}
            for row in top_values_result
        ]

        # Get basic statistics
        stats_query = f"""
            SELECT
                COUNT(*) as total_count,
                COUNT("{column}") as non_null_count,
                COUNT(DISTINCT "{column}") as distinct_count
            FROM {source_alias}
        """
        stats = conn.execute(stats_query).fetchone()
        total_count = stats[0]
        non_null_count = stats[1]
        distinct_count = stats[2]
        null_count = total_count - non_null_count

        result = {
            "source": source_alias,
            "column": column,
            "column_type": col_type,
            "total_count": total_count,
            "null_count": null_count,
            "null_percentage": round((null_count / total_count * 100) if total_count > 0 else 0, 2),
            "distinct_count": distinct_count,
            "cardinality_ratio": round((distinct_count / total_count) if total_count > 0 else 0, 4),
            "top_values": top_values,
        }

        # Numeric statistics if applicable
        type_lower = col_type.lower()
        is_numeric = any(t in type_lower for t in ["int", "float", "double", "decimal", "numeric"])

        if is_numeric:
            numeric_query = f"""
                SELECT
                    MIN("{column}") as min_val,
                    MAX("{column}") as max_val,
                    AVG("{column}") as avg_val,
                    STDDEV("{column}") as stddev_val,
                    PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY "{column}") as p25,
                    PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY "{column}") as p50,
                    PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY "{column}") as p75
                FROM {source_alias}
                WHERE "{column}" IS NOT NULL
            """
            try:
                numeric_stats = conn.execute(numeric_query).fetchone()
                result["numeric_stats"] = {
                    "min": numeric_stats[0],
                    "max": numeric_stats[1],
                    "mean": round(numeric_stats[2], 4) if numeric_stats[2] else None,
                    "stddev": round(numeric_stats[3], 4) if numeric_stats[3] else None,
                    "percentiles": {
                        "p25": numeric_stats[4],
                        "p50": numeric_stats[5],
                        "p75": numeric_stats[6],
                    },
                }
            except Exception:
                pass  # Skip numeric stats if query fails

        # String statistics for text columns
        is_string = "varchar" in type_lower or "text" in type_lower or "string" in type_lower

        if is_string:
            length_query = f"""
                SELECT
                    MIN(LENGTH("{column}")) as min_len,
                    MAX(LENGTH("{column}")) as max_len,
                    AVG(LENGTH("{column}")) as avg_len
                FROM {source_alias}
                WHERE "{column}" IS NOT NULL
            """
            try:
                length_stats = conn.execute(length_query).fetchone()
                result["string_stats"] = {
                    "min_length": length_stats[0],
                    "max_length": length_stats[1],
                    "avg_length": round(length_stats[2], 2) if length_stats[2] else None,
                }
            except Exception:
                pass

        # Pattern detection
        if include_patterns and is_string:
            # Sample values for pattern detection
            sample_query = f"""
                SELECT DISTINCT "{column}"
                FROM {source_alias}
                WHERE "{column}" IS NOT NULL
                LIMIT 1000
            """
            sample_values = [row[0] for row in conn.execute(sample_query).fetchall()]

            if sample_values:
                patterns_detected = []
                for pattern_name, pattern_regex in PATTERNS.items():
                    matches = sum(1 for v in sample_values if pattern_regex.match(str(v)))
                    if matches > 0:
                        match_pct = (matches / len(sample_values)) * 100
                        if match_pct >= 5:  # Only report if at least 5% match
                            patterns_detected.append({
                                "pattern": pattern_name,
                                "match_percentage": round(match_pct, 1),
                                "sample_matches": matches,
                                "sample_size": len(sample_values),
                            })

                if patterns_detected:
                    result["patterns_detected"] = sorted(
                        patterns_detected,
                        key=lambda x: x["match_percentage"],
                        reverse=True,
                    )

        # Empty value analysis for strings
        if is_string:
            empty_query = f"""
                SELECT COUNT(*)
                FROM {source_alias}
                WHERE "{column}" = '' OR TRIM("{column}") = ''
            """
            try:
                empty_count = conn.execute(empty_query).fetchone()[0]
                if empty_count > 0:
                    result["empty_string_count"] = empty_count
                    result["empty_string_percentage"] = round(
                        (empty_count / total_count * 100) if total_count > 0 else 0, 2
                    )
            except Exception:
                pass

        return json.dumps(result, indent=2)

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "error_type": "unexpected_error",
            "source_alias": source_alias,
            "column": column,
        }, indent=2)
