"""Tests for the profiling tool."""

import json
from pathlib import Path

import pytest

from weaver.tools.profiling import profile_data_source


@pytest.mark.asyncio
async def test_profile_data_source_basic(sample_csv_path: Path):
    """Test basic profiling of the sample music tracks CSV."""
    result = await profile_data_source(str(sample_csv_path))
    data = json.loads(result)

    # Should have expected structure
    assert "summary" in data
    assert "columns" in data
    assert "blocking_key_suggestions" in data
    assert "data_quality_flags" in data

    # Check summary values for music_tracks.csv
    summary = data["summary"]
    assert summary["total_records"] == 15
    assert summary["unique_records"] == 15  # No exact duplicates
    assert summary["duplicate_records"] == 0
    assert summary["sampled"] is False


@pytest.mark.asyncio
async def test_profile_data_source_columns(sample_csv_path: Path):
    """Test that column statistics are correctly calculated."""
    result = await profile_data_source(str(sample_csv_path))
    data = json.loads(result)

    columns = {col["name"]: col for col in data["columns"]}

    # Check track_id column (unique, no nulls)
    assert "track_id" in columns
    track_id = columns["track_id"]
    assert track_id["distinct_count"] == 15
    assert track_id["null_count"] == 0
    assert track_id["cardinality_ratio"] == 1.0

    # Check artist column (6 distinct artists)
    assert "artist" in columns
    artist = columns["artist"]
    assert artist["distinct_count"] == 6
    assert artist["null_count"] == 0

    # Check isrc column (has nulls)
    assert "isrc" in columns
    isrc = columns["isrc"]
    assert isrc["null_count"] == 4
    assert isrc["null_percentage"] > 0


@pytest.mark.asyncio
async def test_profile_data_source_with_sampling(sample_csv_path: Path):
    """Test profiling with sample size limit."""
    result = await profile_data_source(str(sample_csv_path), sample_size=5)
    data = json.loads(result)

    summary = data["summary"]
    assert summary["total_records"] == 5
    assert summary["sampled"] is True
    assert summary["sample_size"] == 5


@pytest.mark.asyncio
async def test_profile_data_source_blocking_suggestions(sample_csv_path: Path):
    """Test that blocking key suggestions are generated."""
    result = await profile_data_source(str(sample_csv_path))
    data = json.loads(result)

    suggestions = data["blocking_key_suggestions"]
    assert len(suggestions) > 0

    # Suggestions should have required fields
    for suggestion in suggestions:
        assert "column" in suggestion
        assert "score" in suggestion
        assert "rationale" in suggestion
        assert 0 <= suggestion["score"] <= 1

    # Suggestions should be sorted by score descending
    scores = [s["score"] for s in suggestions]
    assert scores == sorted(scores, reverse=True)


@pytest.mark.asyncio
async def test_profile_data_source_missing_file():
    """Test error handling for missing file."""
    result = await profile_data_source("/nonexistent/path/file.csv")
    data = json.loads(result)

    assert "error" in data
    assert "source_path" in data
    assert "nonexistent" in data["source_path"]


@pytest.mark.asyncio
async def test_profile_data_source_parquet(temp_parquet_file: Path):
    """Test profiling of Parquet files."""
    result = await profile_data_source(str(temp_parquet_file))
    data = json.loads(result)

    assert "error" not in data
    summary = data["summary"]
    assert summary["total_records"] == 3


@pytest.mark.asyncio
async def test_profile_data_source_duplicates(temp_csv_with_duplicates: Path):
    """Test detection of duplicate records."""
    result = await profile_data_source(str(temp_csv_with_duplicates))
    data = json.loads(result)

    summary = data["summary"]
    assert summary["total_records"] == 5
    assert summary["unique_records"] == 3  # 2 duplicates
    assert summary["duplicate_records"] == 2
    assert summary["duplicate_percentage"] == 40.0


@pytest.mark.asyncio
async def test_profile_data_source_high_null_warning(temp_csv_high_nulls: Path):
    """Test that high null percentage triggers a warning."""
    result = await profile_data_source(str(temp_csv_high_nulls))
    data = json.loads(result)

    flags = data["data_quality_flags"]
    # Should have a warning about high nulls
    high_null_warnings = [
        f for f in flags
        if f["severity"] == "warning" and "null" in f["message"].lower()
    ]
    assert len(high_null_warnings) > 0


@pytest.mark.asyncio
async def test_profile_data_source_high_duplicate_warning(temp_csv_with_duplicates: Path):
    """Test that high duplicate rate triggers a warning."""
    result = await profile_data_source(str(temp_csv_with_duplicates))
    data = json.loads(result)

    flags = data["data_quality_flags"]
    # Should have a warning about duplicates (40% > 10%)
    duplicate_warnings = [
        f for f in flags
        if f["severity"] == "warning" and "duplicate" in f["message"].lower()
    ]
    assert len(duplicate_warnings) > 0
