"""Pydantic models for tool input validation."""

import re
from pydantic import BaseModel, Field, field_validator


class ProfileDataSourceInput(BaseModel):
    """Input schema for profile_data_source tool."""

    source_path: str = Field(
        ...,
        description="Path to CSV or Parquet file to profile"
    )
    sample_size: int | None = Field(
        None,
        description="Optional: Limit analysis to N rows for large files",
        gt=0
    )


class IngestSourceInput(BaseModel):
    """Input schema for ingest_source tool."""

    source_path: str = Field(
        ...,
        description="Path to CSV or Parquet file"
    )
    alias: str = Field(
        ...,
        description="Unique alias for this source (lowercase, alphanumeric with underscores)"
    )
    metadata: dict | None = Field(
        None,
        description="Optional metadata tags for this source"
    )
    sample_size: int | None = Field(
        None,
        description="Limit rows for large files",
        gt=0
    )

    @field_validator("alias")
    @classmethod
    def validate_alias(cls, v: str) -> str:
        if not re.match(r'^[a-z][a-z0-9_]*$', v):
            raise ValueError(
                "Alias must start with lowercase letter and contain only "
                "lowercase letters, numbers, and underscores"
            )
        return v


class AnalyzeSchemaAlignmentInput(BaseModel):
    """Input schema for analyze_schema_alignment tool."""

    source_aliases: list[str] = Field(
        ...,
        description="List of registered source aliases to compare",
        min_length=2
    )
    similarity_threshold: float = Field(
        0.7,
        description="Minimum similarity score for fuzzy matching (0-1)",
        ge=0.0,
        le=1.0
    )


class ProfileAttributeDistributionInput(BaseModel):
    """Input schema for profile_attribute_distribution tool."""

    source_alias: str = Field(
        ...,
        description="Alias of a registered data source"
    )
    column: str = Field(
        ...,
        description="Column name to analyze"
    )
    top_n: int = Field(
        20,
        description="Number of top values to return",
        gt=0,
        le=1000
    )
    include_patterns: bool = Field(
        True,
        description="Detect data patterns like email, phone"
    )
