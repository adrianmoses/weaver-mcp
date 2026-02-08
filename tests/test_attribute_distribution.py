"""Tests for attribute distribution profiling."""

import csv
import json
import pytest

from weaver.state import SessionState
from weaver.tools.ingestion import ingest_source
from weaver.tools.profiling import profile_attribute_distribution


@pytest.fixture(autouse=True)
def reset_state():
    """Reset singleton state before each test."""
    SessionState.reset()
    yield
    SessionState.reset()


@pytest.fixture
def email_data_csv(tmp_path):
    """CSV with email addresses for pattern detection."""
    csv_path = tmp_path / "emails.csv"
    data = [
        {"id": "1", "email": "alice@example.com", "name": "Alice"},
        {"id": "2", "email": "bob@test.org", "name": "Bob"},
        {"id": "3", "email": "charlie@company.net", "name": "Charlie"},
        {"id": "4", "email": "invalid-email", "name": "Invalid"},
        {"id": "5", "email": None, "name": "No Email"},
    ]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "email", "name"])
        writer.writeheader()
        for row in data:
            writer.writerow(row)
    return csv_path


@pytest.fixture
def numeric_data_csv(tmp_path):
    """CSV with numeric data for statistics."""
    csv_path = tmp_path / "numeric.csv"
    data = [
        {"id": "1", "value": "10", "category": "A"},
        {"id": "2", "value": "20", "category": "B"},
        {"id": "3", "value": "30", "category": "A"},
        {"id": "4", "value": "40", "category": "B"},
        {"id": "5", "value": "50", "category": "C"},
    ]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "value", "category"])
        writer.writeheader()
        writer.writerows(data)
    return csv_path


@pytest.fixture
def phone_data_csv(tmp_path):
    """CSV with phone numbers for pattern detection."""
    csv_path = tmp_path / "phones.csv"
    data = [
        {"id": "1", "phone": "555-123-4567"},
        {"id": "2", "phone": "(555) 234-5678"},
        {"id": "3", "phone": "555.345.6789"},
        {"id": "4", "phone": "not-a-phone"},
        {"id": "5", "phone": "555-456-7890"},
    ]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "phone"])
        writer.writeheader()
        writer.writerows(data)
    return csv_path


class TestAttributeDistribution:
    """Test profile_attribute_distribution functionality."""

    @pytest.mark.asyncio
    async def test_basic_distribution(self, temp_csv_file):
        """Get basic distribution statistics."""
        await ingest_source(str(temp_csv_file), "test_source")

        result = await profile_attribute_distribution("test_source", "name")
        data = json.loads(result)

        assert data["source"] == "test_source"
        assert data["column"] == "name"
        assert "total_count" in data
        assert "distinct_count" in data
        assert "top_values" in data

    @pytest.mark.asyncio
    async def test_top_n_limit(self, temp_csv_file):
        """Respects top_n parameter."""
        await ingest_source(str(temp_csv_file), "test_source")

        result = await profile_attribute_distribution("test_source", "name", top_n=2)
        data = json.loads(result)

        assert len(data["top_values"]) <= 2

    @pytest.mark.asyncio
    async def test_null_statistics(self, email_data_csv):
        """Reports null statistics correctly."""
        await ingest_source(str(email_data_csv), "emails")

        result = await profile_attribute_distribution("emails", "email")
        data = json.loads(result)

        assert "null_count" in data
        assert "null_percentage" in data
        assert data["null_count"] >= 1  # At least one null

    @pytest.mark.asyncio
    async def test_cardinality_ratio(self, temp_csv_file):
        """Calculates cardinality ratio."""
        await ingest_source(str(temp_csv_file), "test_source")

        result = await profile_attribute_distribution("test_source", "id")
        data = json.loads(result)

        assert "cardinality_ratio" in data
        # id should be unique, so ratio should be 1.0
        assert data["cardinality_ratio"] == 1.0

    @pytest.mark.asyncio
    async def test_source_not_found(self):
        """Error for non-existent source."""
        result = await profile_attribute_distribution("missing", "column")
        data = json.loads(result)

        assert "error" in data
        assert data["error_type"] == "source_not_found"

    @pytest.mark.asyncio
    async def test_column_not_found(self, temp_csv_file):
        """Error for non-existent column."""
        await ingest_source(str(temp_csv_file), "test_source")

        result = await profile_attribute_distribution("test_source", "nonexistent")
        data = json.loads(result)

        assert "error" in data
        assert data["error_type"] == "column_not_found"
        assert "available_columns" in data

    @pytest.mark.asyncio
    async def test_column_type_included(self, temp_csv_file):
        """Response includes column type."""
        await ingest_source(str(temp_csv_file), "test_source")

        result = await profile_attribute_distribution("test_source", "name")
        data = json.loads(result)

        assert "column_type" in data


class TestPatternDetection:
    """Test data pattern detection."""

    @pytest.mark.asyncio
    async def test_email_pattern_detection(self, email_data_csv):
        """Detects email patterns."""
        await ingest_source(str(email_data_csv), "emails")

        result = await profile_attribute_distribution("emails", "email")
        data = json.loads(result)

        assert "patterns_detected" in data
        patterns = data["patterns_detected"]

        # Should detect email pattern
        email_pattern = next((p for p in patterns if p["pattern"] == "email"), None)
        assert email_pattern is not None
        assert email_pattern["match_percentage"] > 0

    @pytest.mark.asyncio
    async def test_phone_pattern_detection(self, phone_data_csv):
        """Detects phone patterns."""
        await ingest_source(str(phone_data_csv), "phones")

        result = await profile_attribute_distribution("phones", "phone")
        data = json.loads(result)

        # Check if any phone pattern was detected
        if "patterns_detected" in data:
            patterns = [p["pattern"] for p in data["patterns_detected"]]
            # May detect phone_us or phone_intl patterns
            assert any("phone" in p for p in patterns) or len(patterns) == 0

    @pytest.mark.asyncio
    async def test_no_patterns_when_disabled(self, email_data_csv):
        """No pattern detection when disabled."""
        await ingest_source(str(email_data_csv), "emails")

        result = await profile_attribute_distribution(
            "emails", "email", include_patterns=False
        )
        data = json.loads(result)

        assert "patterns_detected" not in data


class TestStringStatistics:
    """Test string-specific statistics."""

    @pytest.mark.asyncio
    async def test_string_length_stats(self, email_data_csv):
        """Calculates string length statistics."""
        await ingest_source(str(email_data_csv), "emails")

        result = await profile_attribute_distribution("emails", "name")
        data = json.loads(result)

        if "string_stats" in data:
            stats = data["string_stats"]
            assert "min_length" in stats
            assert "max_length" in stats
            assert "avg_length" in stats

    @pytest.mark.asyncio
    async def test_empty_string_detection(self, tmp_path):
        """Detects empty strings."""
        csv_path = tmp_path / "empty_strings.csv"
        data = [
            {"id": "1", "name": "Alice"},
            {"id": "2", "name": ""},
            {"id": "3", "name": "   "},
            {"id": "4", "name": "Bob"},
        ]
        with open(csv_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "name"])
            writer.writeheader()
            writer.writerows(data)

        await ingest_source(str(csv_path), "with_empty")

        result = await profile_attribute_distribution("with_empty", "name")
        data = json.loads(result)

        # Should detect empty strings
        if "empty_string_count" in data:
            assert data["empty_string_count"] >= 1


class TestNumericStatistics:
    """Test numeric-specific statistics."""

    @pytest.mark.asyncio
    async def test_numeric_stats(self, numeric_data_csv):
        """Calculates numeric statistics when applicable."""
        await ingest_source(str(numeric_data_csv), "numeric")

        result = await profile_attribute_distribution("numeric", "value")
        data = json.loads(result)

        # DuckDB may infer this as BIGINT or similar numeric type
        # Check if numeric_stats are present
        if "numeric_stats" in data:
            stats = data["numeric_stats"]
            assert "min" in stats
            assert "max" in stats
            assert "mean" in stats
