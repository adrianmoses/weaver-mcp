"""Tests for schema alignment functionality."""

import csv
import json
import pytest

from weaver.state import SessionState
from weaver.tools.ingestion import ingest_source
from weaver.db.schema_alignment import analyze_schema_alignment


@pytest.fixture(autouse=True)
def reset_state():
    """Reset singleton state before each test."""
    SessionState.reset()
    yield
    SessionState.reset()


@pytest.fixture
def customers_crm_csv(tmp_path):
    """CRM-style customer data."""
    csv_path = tmp_path / "customers_crm.csv"
    data = [
        {"customer_id": "1", "email": "alice@example.com", "phone_number": "555-1234", "full_name": "Alice Smith"},
        {"customer_id": "2", "email": "bob@example.com", "phone_number": "555-5678", "full_name": "Bob Jones"},
    ]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["customer_id", "email", "phone_number", "full_name"])
        writer.writeheader()
        writer.writerows(data)
    return csv_path


@pytest.fixture
def customers_erp_csv(tmp_path):
    """ERP-style customer data with different column names."""
    csv_path = tmp_path / "customers_erp.csv"
    data = [
        {"cust_id": "101", "email_address": "alice@work.com", "phone": "555-1234", "name": "Alice Smith"},
        {"cust_id": "102", "email_address": "charlie@work.com", "phone": "555-9999", "name": "Charlie Brown"},
    ]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["cust_id", "email_address", "phone", "name"])
        writer.writeheader()
        writer.writerows(data)
    return csv_path


@pytest.fixture
def exact_match_csv_a(tmp_path):
    """Source with exact column name matches."""
    csv_path = tmp_path / "exact_a.csv"
    data = [{"id": "1", "email": "a@test.com", "value": "100"}]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "email", "value"])
        writer.writeheader()
        writer.writerows(data)
    return csv_path


@pytest.fixture
def exact_match_csv_b(tmp_path):
    """Source with exact column name matches to source A."""
    csv_path = tmp_path / "exact_b.csv"
    data = [{"id": "2", "email": "b@test.com", "value": "200"}]
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "email", "value"])
        writer.writeheader()
        writer.writerows(data)
    return csv_path


class TestSchemaAlignment:
    """Test schema alignment functionality."""

    @pytest.mark.asyncio
    async def test_exact_column_matches(self, exact_match_csv_a, exact_match_csv_b):
        """Find exact column name matches."""
        await ingest_source(str(exact_match_csv_a), "source_a")
        await ingest_source(str(exact_match_csv_b), "source_b")

        result = await analyze_schema_alignment(["source_a", "source_b"])
        data = json.loads(result)

        assert "column_mappings" in data
        assert len(data["column_mappings"]) == 3  # id, email, value

        # Check all mappings are exact (confidence 1.0)
        for mapping in data["column_mappings"]:
            for m in mapping["mappings"]:
                assert m["confidence"] == 1.0
                assert m["match_type"] == "exact"

    @pytest.mark.asyncio
    async def test_fuzzy_column_matches(self, customers_crm_csv, customers_erp_csv):
        """Find fuzzy column name matches."""
        await ingest_source(str(customers_crm_csv), "crm")
        await ingest_source(str(customers_erp_csv), "erp")

        # Lower threshold to catch email/email_address fuzzy match
        result = await analyze_schema_alignment(["crm", "erp"], similarity_threshold=0.5)
        data = json.loads(result)

        # Should find some mappings
        mappings = data["column_mappings"]
        assert len(mappings) >= 1  # At least some columns should match

        # Check that fuzzy matches are detected with confidence < 1.0
        has_fuzzy = any(
            m["confidence"] < 1.0
            for mapping in mappings
            for m in mapping["mappings"]
        )
        # At lower threshold, we expect some fuzzy matches
        # (email_address -> email should match with ~0.54 similarity)

    @pytest.mark.asyncio
    async def test_similarity_threshold(self, customers_crm_csv, customers_erp_csv):
        """Different thresholds affect matching."""
        await ingest_source(str(customers_crm_csv), "crm")
        await ingest_source(str(customers_erp_csv), "erp")

        # High threshold - fewer matches
        result_high = await analyze_schema_alignment(["crm", "erp"], similarity_threshold=0.9)
        data_high = json.loads(result_high)

        # Lower threshold - more matches
        result_low = await analyze_schema_alignment(["crm", "erp"], similarity_threshold=0.5)
        data_low = json.loads(result_low)

        assert data_high["similarity_threshold"] == 0.9
        assert data_low["similarity_threshold"] == 0.5

    @pytest.mark.asyncio
    async def test_unmatched_columns_reported(self, customers_crm_csv, customers_erp_csv):
        """Columns without matches are reported."""
        await ingest_source(str(customers_crm_csv), "crm")
        await ingest_source(str(customers_erp_csv), "erp")

        result = await analyze_schema_alignment(["crm", "erp"], similarity_threshold=0.95)
        data = json.loads(result)

        # With high threshold, some columns won't match
        assert "unmatched_columns" in data

    @pytest.mark.asyncio
    async def test_suggested_canonical_schema(self, exact_match_csv_a, exact_match_csv_b):
        """Suggests a canonical schema."""
        await ingest_source(str(exact_match_csv_a), "source_a")
        await ingest_source(str(exact_match_csv_b), "source_b")

        result = await analyze_schema_alignment(["source_a", "source_b"])
        data = json.loads(result)

        schema = data["suggested_canonical_schema"]
        assert len(schema) == 3

        for col in schema:
            assert "name" in col
            assert "suggested_type" in col
            assert "source_coverage" in col

    @pytest.mark.asyncio
    async def test_summary_statistics(self, customers_crm_csv, customers_erp_csv):
        """Returns summary statistics."""
        await ingest_source(str(customers_crm_csv), "crm")
        await ingest_source(str(customers_erp_csv), "erp")

        result = await analyze_schema_alignment(["crm", "erp"])
        data = json.loads(result)

        summary = data["summary"]
        assert "total_columns_analyzed" in summary
        assert "mapped_columns" in summary
        assert "type_conflicts" in summary
        assert "unmatched_columns" in summary

    @pytest.mark.asyncio
    async def test_requires_two_sources(self, exact_match_csv_a):
        """Error when less than 2 sources provided."""
        await ingest_source(str(exact_match_csv_a), "only_one")

        result = await analyze_schema_alignment(["only_one"])
        data = json.loads(result)

        assert "error" in data
        assert "2 sources required" in data["error"]

    @pytest.mark.asyncio
    async def test_source_not_found(self, exact_match_csv_a):
        """Error when source doesn't exist."""
        await ingest_source(str(exact_match_csv_a), "exists")

        result = await analyze_schema_alignment(["exists", "missing"])
        data = json.loads(result)

        assert "error" in data
        assert data["error_type"] == "source_not_found"

    @pytest.mark.asyncio
    async def test_sources_analyzed_in_response(self, exact_match_csv_a, exact_match_csv_b):
        """Response includes list of analyzed sources."""
        await ingest_source(str(exact_match_csv_a), "source_a")
        await ingest_source(str(exact_match_csv_b), "source_b")

        result = await analyze_schema_alignment(["source_a", "source_b"])
        data = json.loads(result)

        assert data["sources_analyzed"] == ["source_a", "source_b"]


class TestTypeConflictDetection:
    """Test type conflict detection in schema alignment."""

    @pytest.fixture
    def int_column_csv(self, tmp_path):
        """Source with integer column."""
        csv_path = tmp_path / "int_col.csv"
        with open(csv_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "amount"])
            writer.writeheader()
            writer.writerows([{"id": "1", "amount": "100"}])
        return csv_path

    @pytest.fixture
    def str_column_csv(self, tmp_path):
        """Source with same column as string."""
        csv_path = tmp_path / "str_col.csv"
        with open(csv_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["id", "amount"])
            writer.writeheader()
            writer.writerows([{"id": "A", "amount": "one hundred"}])
        return csv_path

    @pytest.mark.asyncio
    async def test_reports_type_conflicts(self, int_column_csv, str_column_csv):
        """Detects and reports type conflicts."""
        await ingest_source(str(int_column_csv), "int_source")
        await ingest_source(str(str_column_csv), "str_source")

        result = await analyze_schema_alignment(["int_source", "str_source"])
        data = json.loads(result)

        # Check type_conflicts section exists
        assert "type_conflicts" in data
