"""Tests for session state management."""

import pytest
from pathlib import Path

from weaver.state import SessionState, RegisteredSource


@pytest.fixture(autouse=True)
def reset_state():
    """Reset singleton state before each test."""
    SessionState.reset()
    yield
    SessionState.reset()


@pytest.fixture
def state():
    """Return a fresh SessionState instance."""
    return SessionState()


class TestSessionStateSingleton:
    """Test singleton behavior."""

    def test_singleton_returns_same_instance(self):
        """Multiple calls return the same instance."""
        state1 = SessionState()
        state2 = SessionState()
        assert state1 is state2

    def test_reset_creates_new_instance(self):
        """Reset allows creating a new instance."""
        state1 = SessionState()
        SessionState.reset()
        state2 = SessionState()
        assert state1 is not state2


class TestSourceRegistration:
    """Test source registration functionality."""

    def test_register_csv_source(self, state, temp_csv_file):
        """Register a CSV file successfully."""
        source = state.register_source("test_source", str(temp_csv_file))

        assert source.alias == "test_source"
        assert source.file_type == "csv"
        assert source.row_count == 5
        assert "id" in source.column_names
        assert "name" in source.column_names

    def test_register_parquet_source(self, state, temp_parquet_file):
        """Register a Parquet file successfully."""
        source = state.register_source("parquet_source", str(temp_parquet_file))

        assert source.alias == "parquet_source"
        assert source.file_type == "parquet"
        assert source.row_count == 3

    def test_register_with_sample_size(self, state, temp_csv_file):
        """Register with row limit."""
        source = state.register_source("sampled", str(temp_csv_file), sample_size=2)

        assert source.row_count == 2

    def test_register_with_metadata(self, state, temp_csv_file):
        """Register with custom metadata."""
        metadata = {"source_system": "CRM", "version": "1.0"}
        source = state.register_source("with_meta", str(temp_csv_file), metadata=metadata)

        assert source.metadata == metadata

    def test_duplicate_alias_rejected(self, state, temp_csv_file):
        """Duplicate alias raises error."""
        state.register_source("existing", str(temp_csv_file))

        with pytest.raises(ValueError, match="already registered"):
            state.register_source("existing", str(temp_csv_file))

    def test_invalid_alias_format(self, state, temp_csv_file):
        """Invalid alias format raises error."""
        invalid_aliases = [
            "123start",  # Starts with number
            "Capital",   # Uppercase
            "has-dash",  # Contains dash
            "has space", # Contains space
            "_underscore_start",  # Starts with underscore
        ]

        for alias in invalid_aliases:
            with pytest.raises(ValueError, match="Invalid alias"):
                state.register_source(alias, str(temp_csv_file))

    def test_valid_alias_formats(self, state, temp_csv_file):
        """Valid alias formats work."""
        valid_aliases = ["source1", "my_source", "a", "source_123"]

        for i, alias in enumerate(valid_aliases):
            # Need unique files or reset between each
            source = state.register_source(alias, str(temp_csv_file))
            assert source.alias == alias

    def test_file_not_found(self, state):
        """Non-existent file raises error."""
        with pytest.raises(FileNotFoundError):
            state.register_source("missing", "/nonexistent/path.csv")

    def test_unsupported_file_type(self, state, tmp_path):
        """Unsupported file type raises error."""
        json_file = tmp_path / "data.json"
        json_file.write_text('{"key": "value"}')

        with pytest.raises(ValueError, match="Unsupported file type"):
            state.register_source("json_source", str(json_file))


class TestSourceLookup:
    """Test source lookup functionality."""

    def test_get_source(self, state, temp_csv_file):
        """Get registered source by alias."""
        state.register_source("findme", str(temp_csv_file))
        source = state.get_source("findme")

        assert source is not None
        assert source.alias == "findme"

    def test_get_source_not_found(self, state):
        """Get non-existent source returns None."""
        source = state.get_source("nonexistent")
        assert source is None

    def test_has_source(self, state, temp_csv_file):
        """Check if source exists."""
        state.register_source("exists", str(temp_csv_file))

        assert state.has_source("exists") is True
        assert state.has_source("missing") is False

    def test_list_sources_empty(self, state):
        """List sources when none registered."""
        sources = state.list_sources()
        assert sources == []

    def test_list_sources(self, state, temp_csv_file, temp_parquet_file):
        """List all registered sources."""
        state.register_source("source_a", str(temp_csv_file))
        state.register_source("source_b", str(temp_parquet_file))

        sources = state.list_sources()
        assert len(sources) == 2
        aliases = [s.alias for s in sources]
        assert "source_a" in aliases
        assert "source_b" in aliases


class TestSourceUnregistration:
    """Test source removal."""

    def test_unregister_source(self, state, temp_csv_file):
        """Remove a registered source."""
        state.register_source("todelete", str(temp_csv_file))
        assert state.has_source("todelete")

        result = state.unregister_source("todelete")

        assert result is True
        assert not state.has_source("todelete")

    def test_unregister_nonexistent(self, state):
        """Unregister non-existent source returns False."""
        result = state.unregister_source("missing")
        assert result is False


class TestDuckDBConnection:
    """Test DuckDB connection functionality."""

    def test_get_connection(self, state):
        """Get the shared DuckDB connection."""
        conn = state.get_connection()
        assert conn is not None

    def test_query_registered_view(self, state, temp_csv_file):
        """Query registered source via DuckDB view."""
        state.register_source("queryable", str(temp_csv_file))
        conn = state.get_connection()

        result = conn.execute("SELECT COUNT(*) FROM queryable").fetchone()
        assert result[0] == 5

    def test_view_removed_on_unregister(self, state, temp_csv_file):
        """View is dropped when source is unregistered."""
        state.register_source("viewtest", str(temp_csv_file))
        conn = state.get_connection()

        # View exists
        conn.execute("SELECT 1 FROM viewtest LIMIT 1")

        state.unregister_source("viewtest")

        # View no longer exists
        with pytest.raises(Exception):
            conn.execute("SELECT 1 FROM viewtest LIMIT 1")
