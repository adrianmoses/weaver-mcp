"""Schema alignment utilities for comparing data sources."""

import json
from dataclasses import dataclass

from weaver.state import SessionState
from weaver.utils.text_similarity import column_name_similarity


@dataclass
class ColumnMapping:
    """Represents a mapping between columns across sources."""

    canonical_name: str
    mappings: list[dict]  # [{"source": str, "column": str, "confidence": float}]
    type_conflict: bool = False
    conflicting_types: list[dict] | None = None


def _get_type_category(duckdb_type: str) -> str:
    """Map DuckDB types to broader categories for compatibility checking."""
    type_lower = duckdb_type.lower()

    if "int" in type_lower or "bigint" in type_lower:
        return "integer"
    elif "float" in type_lower or "double" in type_lower or "decimal" in type_lower:
        return "numeric"
    elif "varchar" in type_lower or "text" in type_lower or "string" in type_lower:
        return "string"
    elif "date" in type_lower:
        return "date"
    elif "time" in type_lower:
        return "datetime"
    elif "bool" in type_lower:
        return "boolean"
    else:
        return "other"


def _are_types_compatible(type1: str, type2: str) -> bool:
    """Check if two DuckDB types are compatible for alignment."""
    cat1 = _get_type_category(type1)
    cat2 = _get_type_category(type2)

    # Same category is compatible
    if cat1 == cat2:
        return True

    # Integer and numeric are compatible
    if {cat1, cat2} == {"integer", "numeric"}:
        return True

    # String can hold anything
    if "string" in {cat1, cat2}:
        return True

    return False


async def analyze_schema_alignment(
    source_aliases: list[str],
    similarity_threshold: float = 0.7,
) -> str:
    """
    Compare schemas across multiple registered sources.

    Identifies matching columns, suggests mappings, and detects type conflicts.

    Args:
        source_aliases: List of registered source aliases to compare
        similarity_threshold: Minimum similarity score for fuzzy matching (0-1)

    Returns:
        JSON with column mappings, conflicts, and suggested canonical schema
    """
    try:
        state = SessionState()

        # Validate sources
        if len(source_aliases) < 2:
            return json.dumps({
                "error": "At least 2 sources required for schema alignment",
                "error_type": "validation_error",
            }, indent=2)

        sources = []
        for alias in source_aliases:
            source = state.get_source(alias)
            if source is None:
                return json.dumps({
                    "error": f"Source '{alias}' not found",
                    "error_type": "source_not_found",
                }, indent=2)
            sources.append(source)

        # Build column inventory per source
        # {source_alias: {column_name: column_type}}
        source_columns: dict[str, dict[str, str]] = {}
        for source in sources:
            source_columns[source.alias] = dict(source.column_types)

        # Track which columns have been matched
        matched_columns: dict[str, set[str]] = {alias: set() for alias in source_aliases}

        # Find mappings
        column_mappings: list[ColumnMapping] = []

        # Get all unique column names across sources
        all_columns: list[tuple[str, str, str]] = []  # (alias, column_name, type)
        for alias, cols in source_columns.items():
            for col_name, col_type in cols.items():
                all_columns.append((alias, col_name, col_type))

        # Step 1: Find exact matches (case-insensitive)
        column_groups: dict[str, list[tuple[str, str, str]]] = {}
        for alias, col_name, col_type in all_columns:
            normalized = col_name.lower()
            if normalized not in column_groups:
                column_groups[normalized] = []
            column_groups[normalized].append((alias, col_name, col_type))

        # Create mappings for exact matches
        for canonical, group in column_groups.items():
            if len(group) > 1:
                # Check if multiple sources have this column
                sources_in_group = set(item[0] for item in group)
                if len(sources_in_group) > 1:
                    mappings = []
                    types_seen = {}

                    for alias, col_name, col_type in group:
                        mappings.append({
                            "source": alias,
                            "column": col_name,
                            "confidence": 1.0,
                            "match_type": "exact",
                        })
                        types_seen[alias] = col_type
                        matched_columns[alias].add(col_name)

                    # Check for type conflicts
                    type_categories = set(_get_type_category(t) for t in types_seen.values())
                    has_conflict = len(type_categories) > 1 and "string" not in type_categories

                    mapping = ColumnMapping(
                        canonical_name=canonical,
                        mappings=mappings,
                        type_conflict=has_conflict,
                    )

                    if has_conflict:
                        mapping.conflicting_types = [
                            {"source": alias, "type": t} for alias, t in types_seen.items()
                        ]

                    column_mappings.append(mapping)

        # Step 2: Find fuzzy matches for unmatched columns
        unmatched: dict[str, list[tuple[str, str]]] = {}  # {alias: [(col_name, type)]}
        for alias, cols in source_columns.items():
            unmatched[alias] = [
                (col, col_type) for col, col_type in cols.items()
                if col not in matched_columns[alias]
            ]

        # Collect all fuzzy matches first to avoid race condition
        # (alias1, col1, type1, alias2, col2, type2, similarity)
        fuzzy_matches: list[tuple[str, str, str, str, str, str, float]] = []

        for i, alias1 in enumerate(source_aliases):
            for alias2 in source_aliases[i + 1:]:
                for col1, type1 in unmatched[alias1]:
                    for col2, type2 in unmatched[alias2]:
                        similarity = column_name_similarity(col1, col2)
                        if similarity >= similarity_threshold:
                            fuzzy_matches.append(
                                (alias1, col1, type1, alias2, col2, type2, similarity)
                            )

        # Now process matches - skip if either column already matched
        for alias1, col1, type1, alias2, col2, type2, similarity in fuzzy_matches:
            if col1 in matched_columns[alias1] or col2 in matched_columns[alias2]:
                continue

            # Found a fuzzy match
            canonical = col1.lower()  # Use first source's name as canonical

            # Check if we should add to existing mapping
            existing = None
            for mapping in column_mappings:
                if mapping.canonical_name == canonical:
                    existing = mapping
                    break

            if existing:
                # Add to existing mapping
                existing.mappings.append({
                    "source": alias2,
                    "column": col2,
                    "confidence": round(similarity, 2),
                    "match_type": "fuzzy",
                })
            else:
                # Create new mapping
                mappings = [
                    {
                        "source": alias1,
                        "column": col1,
                        "confidence": 1.0,
                        "match_type": "exact",
                    },
                    {
                        "source": alias2,
                        "column": col2,
                        "confidence": round(similarity, 2),
                        "match_type": "fuzzy",
                    },
                ]

                has_conflict = not _are_types_compatible(type1, type2)

                mapping = ColumnMapping(
                    canonical_name=canonical,
                    mappings=mappings,
                    type_conflict=has_conflict,
                )

                if has_conflict:
                    mapping.conflicting_types = [
                        {"source": alias1, "type": type1},
                        {"source": alias2, "type": type2},
                    ]

                column_mappings.append(mapping)

            matched_columns[alias1].add(col1)
            matched_columns[alias2].add(col2)

        # Build suggested canonical schema
        canonical_schema = []
        for mapping in column_mappings:
            # Determine best type (prefer string for conflicts)
            types_in_mapping = []
            for m in mapping.mappings:
                source = state.get_source(m["source"])
                if source:
                    types_in_mapping.append(source.column_types.get(m["column"], "VARCHAR"))

            if mapping.type_conflict:
                suggested_type = "VARCHAR"  # String can hold anything
            elif types_in_mapping:
                suggested_type = types_in_mapping[0]  # Use first source's type
            else:
                suggested_type = "VARCHAR"

            canonical_schema.append({
                "name": mapping.canonical_name,
                "suggested_type": suggested_type,
                "source_coverage": len(set(m["source"] for m in mapping.mappings)),
            })

        # Identify unmatched columns
        unmatched_columns = []
        for alias, cols in source_columns.items():
            for col_name in cols:
                if col_name not in matched_columns[alias]:
                    unmatched_columns.append({
                        "source": alias,
                        "column": col_name,
                        "type": cols[col_name],
                    })

        # Build type conflicts summary
        type_conflicts = [
            {
                "canonical_name": m.canonical_name,
                "conflicting_types": m.conflicting_types,
            }
            for m in column_mappings if m.type_conflict
        ]

        result = {
            "sources_analyzed": source_aliases,
            "similarity_threshold": similarity_threshold,
            "column_mappings": [
                {
                    "canonical_name": m.canonical_name,
                    "mappings": m.mappings,
                }
                for m in column_mappings
            ],
            "type_conflicts": type_conflicts,
            "unmatched_columns": unmatched_columns,
            "suggested_canonical_schema": canonical_schema,
            "summary": {
                "total_columns_analyzed": sum(len(cols) for cols in source_columns.values()),
                "mapped_columns": len(column_mappings),
                "type_conflicts": len(type_conflicts),
                "unmatched_columns": len(unmatched_columns),
            },
        }

        return json.dumps(result, indent=2)

    except Exception as e:
        return json.dumps({
            "error": str(e),
            "error_type": "unexpected_error",
        }, indent=2)


__all__ = ["analyze_schema_alignment", "ColumnMapping"]
