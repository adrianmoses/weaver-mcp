"""Data ingestion tools for Entity Resolution."""

import json

from weaver.state import SessionState
from weaver.db.duckdb import profile_file


async def ingest_source(
    source_path: str,
    alias: str,
    metadata: dict | None = None,
    sample_size: int | None = None,
) -> str:
    """
    Register a data source with an alias for use in subsequent operations.

    Args:
        source_path: Path to CSV or Parquet file
        alias: Unique alias for this source (lowercase, alphanumeric with underscores)
        metadata: Optional metadata tags
        sample_size: Optional row limit for large files

    Returns:
        JSON confirmation with source details
    """
    try:
        state = SessionState()

        # Register the source
        source = state.register_source(
            alias=alias,
            file_path=source_path,
            metadata=metadata,
            sample_size=sample_size,
        )

        # Run basic profiling for additional insights
        profiling_skipped = False
        try:
            profile_data = profile_file(source_path, sample_size)
            source.profile_data = profile_data
        except Exception:
            # Profiling is optional, don't fail registration
            profiling_skipped = True

        result = {
            "status": "registered",
            "alias": source.alias,
            "file_path": source.file_path,
            "file_type": source.file_type,
            "row_count": source.row_count,
            "column_count": len(source.column_names),
            "columns": source.column_names,
            "column_types": source.column_types,
            "registered_at": source.registered_at.isoformat(),
            "metadata": source.metadata,
        }

        if sample_size:
            result["sampled"] = True
            result["sample_size"] = sample_size

        if profiling_skipped:
            result["profiling_skipped"] = True

        return json.dumps(result, indent=2)

    except FileNotFoundError as e:
        return json.dumps({
            "error": str(e),
            "error_type": "file_not_found",
            "source_path": source_path,
        }, indent=2)

    except ValueError as e:
        return json.dumps({
            "error": str(e),
            "error_type": "validation_error",
            "alias": alias,
        }, indent=2)

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "error_type": "unexpected_error",
            "source_path": source_path,
        }, indent=2)


async def list_sources() -> str:
    """
    List all registered data sources in the current session.

    Returns:
        JSON with source count and details
    """
    try:
        state = SessionState()
        sources = state.list_sources()

        source_list = []
        for source in sources:
            source_info = {
                "alias": source.alias,
                "file_path": source.file_path,
                "file_type": source.file_type,
                "row_count": source.row_count,
                "column_count": len(source.column_names),
                "columns": source.column_names,
                "registered_at": source.registered_at.isoformat(),
            }
            if source.metadata:
                source_info["metadata"] = source.metadata
            source_list.append(source_info)

        result = {
            "source_count": len(sources),
            "sources": source_list,
        }

        return json.dumps(result, indent=2)

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "error_type": "unexpected_error",
        }, indent=2)


__all__ = ["ingest_source", "list_sources"]
