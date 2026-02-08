"""Tests for data ingestion tools."""

import json
import pytest

from weaver.state import SessionState
from weaver.tools.ingestion import ingest_source, list_sources


@pytest.fixture(autouse=True)
def reset_state():
    """Reset singleton state before each test."""
    SessionState.reset()
    yield
    SessionState.reset()


class TestIngestSource:
    """Test ingest_source tool."""

    @pytest.mark.asyncio
    async def test_ingest_csv_success(self, temp_csv_file):
        """Successfully ingest a CSV file."""
        result = await ingest_source(str(temp_csv_file), "customers")

        data = json.loads(result)
        assert data["status"] == "registered"
        assert data["alias"] == "customers"
        assert data["file_type"] == "csv"
        assert data["row_count"] == 5
        assert "id" in data["columns"]
        assert "name" in data["columns"]

    @pytest.mark.asyncio
    async def test_ingest_parquet_success(self, temp_parquet_file):
        """Successfully ingest a Parquet file."""
        result = await ingest_source(str(temp_parquet_file), "scores")

        data = json.loads(result)
        assert data["status"] == "registered"
        assert data["file_type"] == "parquet"
        assert data["row_count"] == 3

    @pytest.mark.asyncio
    async def test_ingest_with_metadata(self, temp_csv_file):
        """Ingest with custom metadata."""
        metadata = {"source_system": "CRM", "region": "US"}
        result = await ingest_source(
            str(temp_csv_file),
            "with_meta",
            metadata=metadata
        )

        data = json.loads(result)
        assert data["metadata"] == metadata

    @pytest.mark.asyncio
    async def test_ingest_with_sample_size(self, temp_csv_file):
        """Ingest with row limit."""
        result = await ingest_source(
            str(temp_csv_file),
            "sampled",
            sample_size=2
        )

        data = json.loads(result)
        assert data["row_count"] == 2
        assert data["sampled"] is True
        assert data["sample_size"] == 2

    @pytest.mark.asyncio
    async def test_ingest_file_not_found(self):
        """Error for non-existent file."""
        result = await ingest_source("/nonexistent/path.csv", "missing")

        data = json.loads(result)
        assert "error" in data
        assert data["error_type"] == "file_not_found"

    @pytest.mark.asyncio
    async def test_ingest_invalid_alias(self, temp_csv_file):
        """Error for invalid alias format."""
        result = await ingest_source(str(temp_csv_file), "Invalid-Alias")

        data = json.loads(result)
        assert "error" in data
        assert data["error_type"] == "validation_error"

    @pytest.mark.asyncio
    async def test_ingest_duplicate_alias(self, temp_csv_file):
        """Error for duplicate alias."""
        await ingest_source(str(temp_csv_file), "duplicate")
        result = await ingest_source(str(temp_csv_file), "duplicate")

        data = json.loads(result)
        assert "error" in data
        assert "already registered" in data["error"]

    @pytest.mark.asyncio
    async def test_ingest_includes_column_types(self, temp_csv_file):
        """Response includes column type information."""
        result = await ingest_source(str(temp_csv_file), "typed")

        data = json.loads(result)
        assert "column_types" in data
        assert len(data["column_types"]) == len(data["columns"])


class TestListSources:
    """Test list_sources tool."""

    @pytest.mark.asyncio
    async def test_list_sources_empty(self):
        """List when no sources registered."""
        result = await list_sources()

        data = json.loads(result)
        assert data["source_count"] == 0
        assert data["sources"] == []

    @pytest.mark.asyncio
    async def test_list_sources_single(self, temp_csv_file):
        """List with one registered source."""
        await ingest_source(str(temp_csv_file), "single")

        result = await list_sources()
        data = json.loads(result)

        assert data["source_count"] == 1
        assert len(data["sources"]) == 1
        assert data["sources"][0]["alias"] == "single"

    @pytest.mark.asyncio
    async def test_list_sources_multiple(self, temp_csv_file, temp_parquet_file):
        """List with multiple registered sources."""
        await ingest_source(str(temp_csv_file), "source_a")
        await ingest_source(str(temp_parquet_file), "source_b")

        result = await list_sources()
        data = json.loads(result)

        assert data["source_count"] == 2
        aliases = [s["alias"] for s in data["sources"]]
        assert "source_a" in aliases
        assert "source_b" in aliases

    @pytest.mark.asyncio
    async def test_list_sources_includes_details(self, temp_csv_file):
        """Listed sources include all relevant details."""
        metadata = {"tag": "test"}
        await ingest_source(str(temp_csv_file), "detailed", metadata=metadata)

        result = await list_sources()
        data = json.loads(result)

        source = data["sources"][0]
        assert "alias" in source
        assert "file_path" in source
        assert "file_type" in source
        assert "row_count" in source
        assert "column_count" in source
        assert "columns" in source
        assert "registered_at" in source
        assert source["metadata"] == metadata
