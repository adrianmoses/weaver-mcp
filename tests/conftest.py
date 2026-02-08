"""Pytest configuration and fixtures for weaver-mcp tests."""

import csv
import tempfile
from pathlib import Path

import pytest

from weaver.state import SessionState


@pytest.fixture(autouse=False)
def reset_session_state():
    """Reset the SessionState singleton. Use in tests that need state isolation."""
    SessionState.reset()
    yield
    SessionState.reset()


@pytest.fixture
def sample_csv_path() -> Path:
    """Return path to the sample music_tracks.csv file."""
    return Path(__file__).parent.parent / "examples" / "sample_data" / "music_tracks.csv"


@pytest.fixture
def temp_csv_file(tmp_path: Path) -> Path:
    """Create a temporary CSV file for testing."""
    csv_path = tmp_path / "test_data.csv"
    data = [
        {"id": "1", "name": "Alice", "email": "alice@example.com", "age": "30"},
        {"id": "2", "name": "Bob", "email": "bob@example.com", "age": "25"},
        {"id": "3", "name": "Alice", "email": "alice@work.com", "age": "30"},
        {"id": "4", "name": "Charlie", "email": None, "age": "35"},
        {"id": "5", "name": "Diana", "email": "diana@example.com", "age": None},
    ]

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "name", "email", "age"])
        writer.writeheader()
        for row in data:
            writer.writerow(row)

    return csv_path


@pytest.fixture
def temp_csv_with_duplicates(tmp_path: Path) -> Path:
    """Create a temporary CSV file with exact duplicate rows."""
    csv_path = tmp_path / "duplicates.csv"
    data = [
        {"id": "1", "name": "Alice", "value": "100"},
        {"id": "1", "name": "Alice", "value": "100"},  # Exact duplicate
        {"id": "2", "name": "Bob", "value": "200"},
        {"id": "3", "name": "Charlie", "value": "300"},
        {"id": "3", "name": "Charlie", "value": "300"},  # Exact duplicate
    ]

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "name", "value"])
        writer.writeheader()
        for row in data:
            writer.writerow(row)

    return csv_path


@pytest.fixture
def temp_csv_high_nulls(tmp_path: Path) -> Path:
    """Create a temporary CSV file with high null percentages."""
    csv_path = tmp_path / "high_nulls.csv"
    # 6 rows, mostly_null column has 4 nulls (66.7%)
    data = [
        {"id": "1", "name": "Alice", "mostly_null": "value1"},
        {"id": "2", "name": "Bob", "mostly_null": ""},
        {"id": "3", "name": "Charlie", "mostly_null": ""},
        {"id": "4", "name": "Diana", "mostly_null": ""},
        {"id": "5", "name": "Eve", "mostly_null": ""},
        {"id": "6", "name": "Frank", "mostly_null": "value2"},
    ]

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["id", "name", "mostly_null"])
        writer.writeheader()
        for row in data:
            writer.writerow(row)

    return csv_path


@pytest.fixture
def temp_parquet_file(tmp_path: Path) -> Path:
    """Create a temporary Parquet file for testing."""
    parquet_path = tmp_path / "test_data.parquet"

    # Use DuckDB to create a simple parquet file
    import duckdb
    conn = duckdb.connect()
    conn.execute(f"""
        COPY (
            SELECT 1 as id, 'Alice' as name, 100 as score
            UNION ALL SELECT 2, 'Bob', 200
            UNION ALL SELECT 3, 'Charlie', 150
        ) TO '{parquet_path}' (FORMAT PARQUET)
    """)
    conn.close()

    return parquet_path
