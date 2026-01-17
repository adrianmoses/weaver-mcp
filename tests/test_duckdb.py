"""Tests for DuckDB utilities."""

from pathlib import Path

import pytest

from weaver.db.duckdb import profile_file, suggest_blocking_keys


class TestProfileFile:
    """Tests for the profile_file function."""

    def test_profile_file_basic(self, sample_csv_path: Path):
        """Test basic file profiling."""
        result = profile_file(str(sample_csv_path))

        assert result["file_path"] == str(sample_csv_path)
        assert result["total_records"] == 15
        assert result["unique_records"] == 15
        assert result["duplicate_records"] == 0
        assert result["sampled"] is False
        assert result["sample_size"] is None
        assert len(result["columns"]) == 7  # 7 columns in music_tracks.csv

    def test_profile_file_with_sampling(self, sample_csv_path: Path):
        """Test profiling with sample size."""
        result = profile_file(str(sample_csv_path), sample_size=5)

        assert result["total_records"] == 5
        assert result["sampled"] is True
        assert result["sample_size"] == 5

    def test_profile_file_missing_file(self):
        """Test error handling for missing file."""
        with pytest.raises(FileNotFoundError) as exc_info:
            profile_file("/nonexistent/path/file.csv")

        assert "File not found" in str(exc_info.value)

    def test_profile_file_unsupported_type(self, tmp_path: Path):
        """Test error handling for unsupported file types."""
        txt_file = tmp_path / "test.txt"
        txt_file.write_text("some content")

        with pytest.raises(ValueError) as exc_info:
            profile_file(str(txt_file))

        assert "Unsupported file type" in str(exc_info.value)

    def test_profile_file_parquet(self, temp_parquet_file: Path):
        """Test profiling of Parquet files."""
        result = profile_file(str(temp_parquet_file))

        assert result["total_records"] == 3
        assert len(result["columns"]) == 3  # id, name, score

    def test_profile_file_column_stats(self, temp_csv_file: Path):
        """Test column-level statistics."""
        result = profile_file(str(temp_csv_file))

        columns = {col["name"]: col for col in result["columns"]}

        # Check id column
        assert columns["id"]["distinct_count"] == 5
        assert columns["id"]["null_count"] == 0

        # Check name column (Alice appears twice)
        assert columns["name"]["distinct_count"] == 4

    def test_profile_file_detects_duplicates(self, temp_csv_with_duplicates: Path):
        """Test duplicate detection."""
        result = profile_file(str(temp_csv_with_duplicates))

        assert result["total_records"] == 5
        assert result["unique_records"] == 3
        assert result["duplicate_records"] == 2


class TestSuggestBlockingKeys:
    """Tests for the suggest_blocking_keys function."""

    def test_suggest_blocking_keys_basic(self, sample_csv_path: Path):
        """Test basic blocking key suggestions."""
        profile_data = profile_file(str(sample_csv_path))
        suggestions = suggest_blocking_keys(profile_data)

        assert isinstance(suggestions, list)
        assert len(suggestions) > 0

        # Each suggestion should have required fields
        for suggestion in suggestions:
            assert "column" in suggestion
            assert "score" in suggestion
            assert "rationale" in suggestion

    def test_suggest_blocking_keys_sorted_by_score(self, sample_csv_path: Path):
        """Test that suggestions are sorted by score descending."""
        profile_data = profile_file(str(sample_csv_path))
        suggestions = suggest_blocking_keys(profile_data)

        scores = [s["score"] for s in suggestions]
        assert scores == sorted(scores, reverse=True)

    def test_suggest_blocking_keys_excludes_high_null(self, temp_csv_high_nulls: Path):
        """Test that columns with >20% nulls are excluded from suggestions."""
        profile_data = profile_file(str(temp_csv_high_nulls))
        suggestions = suggest_blocking_keys(profile_data)

        suggested_columns = [s["column"] for s in suggestions]
        # mostly_null has >20% nulls and should be excluded
        assert "mostly_null" not in suggested_columns

    def test_suggest_blocking_keys_medium_cardinality_preferred(self):
        """Test that medium cardinality columns score higher."""
        # Create a mock profile with varying cardinalities
        profile_data = {
            "columns": [
                {
                    "name": "unique_id",
                    "cardinality_ratio": 1.0,  # Too high
                    "null_percentage": 0,
                    "distinct_count": 100
                },
                {
                    "name": "medium_card",
                    "cardinality_ratio": 0.3,  # Good range
                    "null_percentage": 0,
                    "distinct_count": 30
                },
                {
                    "name": "low_card",
                    "cardinality_ratio": 0.05,  # Good range
                    "null_percentage": 0,
                    "distinct_count": 5
                },
            ]
        }

        suggestions = suggest_blocking_keys(profile_data)

        # Medium cardinality should have higher score
        suggestion_map = {s["column"]: s for s in suggestions}
        assert suggestion_map["medium_card"]["score"] > suggestion_map["unique_id"]["score"]

    def test_suggest_blocking_keys_high_cardinality_warning(self):
        """Test that high cardinality columns get a warning in rationale."""
        profile_data = {
            "columns": [
                {
                    "name": "unique_id",
                    "cardinality_ratio": 0.9,  # Very high
                    "null_percentage": 0,
                    "distinct_count": 90
                }
            ]
        }

        suggestions = suggest_blocking_keys(profile_data)

        assert len(suggestions) == 1
        assert "prefixes" in suggestions[0]["rationale"].lower() or "n-gram" in suggestions[0]["rationale"].lower()

    def test_suggest_blocking_keys_empty_when_all_high_nulls(self):
        """Test that no suggestions when all columns have high nulls."""
        profile_data = {
            "columns": [
                {
                    "name": "col1",
                    "cardinality_ratio": 0.3,
                    "null_percentage": 50,  # Too many nulls
                    "distinct_count": 10
                },
                {
                    "name": "col2",
                    "cardinality_ratio": 0.2,
                    "null_percentage": 30,  # Too many nulls
                    "distinct_count": 8
                }
            ]
        }

        suggestions = suggest_blocking_keys(profile_data)
        assert len(suggestions) == 0
