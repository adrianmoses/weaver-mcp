"""Pydantic models for tool input validation."""

from pydantic import BaseModel, Field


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
