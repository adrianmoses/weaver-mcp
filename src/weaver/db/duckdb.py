"""DuckDB utilities for analytical queries on CSV/Parquet files."""

import duckdb
from pathlib import Path


def profile_file(file_path: str, sample_size: int | None = None) -> dict:
    """
    Profile a CSV or Parquet file using DuckDB.
    
    Returns comprehensive data quality metrics.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    conn = duckdb.connect()
    
    # Determine file type and read
    suffix = path.suffix.lower()
    if suffix == '.csv':
        table_ref = f"read_csv_auto('{file_path}')"
    elif suffix in ['.parquet', '.pq']:
        table_ref = f"read_parquet('{file_path}')"
    else:
        raise ValueError(f"Unsupported file type: {suffix}. Use .csv or .parquet")
    
    # Apply sampling if requested
    if sample_size:
        table_ref = f"(SELECT * FROM {table_ref} LIMIT {sample_size})"
    
    # Get basic stats
    total_records = conn.execute(f"""
        SELECT COUNT(*) as total_records
        FROM {table_ref}
    """).fetchone()[0]

    unique_records = conn.execute(f"""
        SELECT COUNT(*) as unique_records
        FROM (SELECT DISTINCT * FROM {table_ref})
    """).fetchone()[0]

    basic_stats = (total_records, unique_records)
    
    # Get column information
    columns_info = conn.execute(f"""
        DESCRIBE SELECT * FROM {table_ref}
    """).fetchall()
    
    # Build column-level statistics
    column_stats = []
    for col_name, col_type, *_ in columns_info:
        stats = conn.execute(f"""
            SELECT 
                '{col_name}' as column_name,
                '{col_type}' as data_type,
                COUNT(*) as non_null_count,
                COUNT(DISTINCT "{col_name}") as distinct_count,
                SUM(CASE WHEN "{col_name}" IS NULL THEN 1 ELSE 0 END) as null_count
            FROM {table_ref}
        """).fetchone()
        
        total_records = basic_stats[0]
        null_pct = (stats[4] / total_records * 100) if total_records > 0 else 0
        cardinality_ratio = (stats[3] / total_records) if total_records > 0 else 0
        
        column_stats.append({
            "name": stats[0],
            "type": stats[1],
            "non_null_count": stats[2],
            "distinct_count": stats[3],
            "null_count": stats[4],
            "null_percentage": round(null_pct, 2),
            "cardinality_ratio": round(cardinality_ratio, 4)
        })
    
    conn.close()
    
    return {
        "file_path": file_path,
        "total_records": basic_stats[0],
        "unique_records": basic_stats[1],
        "duplicate_records": basic_stats[0] - basic_stats[1],
        "sampled": sample_size is not None,
        "sample_size": sample_size,
        "columns": column_stats
    }


# Blocking key scoring thresholds
# See README.md "Blocking Key Scoring" for detailed explanation
BLOCKING_KEY_NULL_THRESHOLD = 20  # Max null percentage to consider a column
BLOCKING_KEY_MIN_CARDINALITY = 0.01  # Min cardinality ratio (1% unique)
BLOCKING_KEY_MAX_CARDINALITY = 0.5  # Max ideal cardinality ratio (50% unique)
BLOCKING_KEY_HIGH_CARD_SCORE = 0.3  # Score for high-cardinality columns


def suggest_blocking_keys(profile_data: dict) -> list[dict]:
    """
    Analyze column statistics to suggest potential blocking keys.

    Good blocking keys have:
    - Medium cardinality (1-50% unique values) - not too broad, not too narrow
    - Low null percentage (<20%) - nulls can't be used for blocking
    - Not too high cardinality (avoid unique IDs that defeat blocking purpose)

    Returns columns ranked by blocking suitability score (0-1).
    """
    suggestions = []

    for col in profile_data["columns"]:
        # Skip columns with too many nulls - nulls can't participate in blocking
        if col["null_percentage"] > BLOCKING_KEY_NULL_THRESHOLD:
            continue

        cardinality = col["cardinality_ratio"]

        # Ideal range: 1% to 50% unique values
        # Too low (<1%): column doesn't discriminate enough (e.g., gender)
        # Too high (>50%): approaches unique IDs, defeating blocking purpose
        if BLOCKING_KEY_MIN_CARDINALITY <= cardinality <= BLOCKING_KEY_MAX_CARDINALITY:
            # Score scales linearly with cardinality, capped at 1.0
            # Higher cardinality = more selective blocking = higher score
            score = min(cardinality * 2, 1.0)
            suggestions.append({
                "column": col["name"],
                "score": round(score, 2),
                "rationale": f"Good cardinality ({col['distinct_count']:,} distinct values, "
                            f"{col['null_percentage']:.1f}% nulls)"
            })
        elif cardinality > BLOCKING_KEY_MAX_CARDINALITY:
            # High cardinality columns get a lower fixed score with guidance
            suggestions.append({
                "column": col["name"],
                "score": BLOCKING_KEY_HIGH_CARD_SCORE,
                "rationale": f"Very high cardinality ({col['distinct_count']:,} distinct) - "
                            "consider using prefixes or n-grams"
            })
    
    # Sort by score descending
    suggestions.sort(key=lambda x: x["score"], reverse=True)
    
    return suggestions
