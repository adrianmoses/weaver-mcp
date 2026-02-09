"""Session state management for Weaver MCP server."""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any
import re

import duckdb

__all__ = ["SessionState", "RegisteredSource"]


@dataclass
class RegisteredSource:
    """Represents a registered data source in the session."""

    alias: str
    file_path: str
    file_type: str  # "csv" or "parquet"
    registered_at: datetime
    row_count: int
    column_names: list[str]
    column_types: dict[str, str]
    metadata: dict[str, Any] = field(default_factory=dict)
    profile_data: dict[str, Any] | None = None


class SessionState:
    """
    Singleton managing session-scoped source registry.

    Uses DuckDB for analytical queries and maintains an in-memory
    registry of data sources.
    """

    _instance: "SessionState | None" = None

    def __new__(cls) -> "SessionState":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self) -> None:
        """Initialize the session state."""
        self._conn = duckdb.connect()
        self._sources: dict[str, RegisteredSource] = {}

    @classmethod
    def reset(cls) -> None:
        """Reset the singleton instance. Primarily for testing."""
        if cls._instance is not None:
            cls._instance._conn.close()
            cls._instance = None

    def get_connection(self) -> duckdb.DuckDBPyConnection:
        """Return the shared DuckDB connection."""
        return self._conn

    def register_source(
        self,
        alias: str,
        file_path: str,
        metadata: dict | None = None,
        sample_size: int | None = None,
    ) -> RegisteredSource:
        """
        Register a data source with an alias.

        Creates a DuckDB view for the source and stores metadata.

        Args:
            alias: Unique identifier for this source (must be valid SQL identifier)
            file_path: Path to CSV or Parquet file
            metadata: Optional metadata tags
            sample_size: Optional row limit for large files

        Returns:
            RegisteredSource with source information

        Raises:
            ValueError: If alias is invalid or already exists
            FileNotFoundError: If file does not exist
        """
        # Validate alias format (valid SQL identifier)
        if not re.match(r'^[a-z][a-z0-9_]*$', alias):
            raise ValueError(
                f"Invalid alias '{alias}'. Must start with lowercase letter "
                "and contain only lowercase letters, numbers, and underscores."
            )

        # Check for duplicate alias
        if alias in self._sources:
            raise ValueError(f"Source alias '{alias}' already registered.")

        # Validate file exists
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        # Determine file type
        suffix = path.suffix.lower()
        if suffix == '.csv':
            file_type = "csv"
            read_func = f"read_csv_auto('{file_path}')"
        elif suffix in ['.parquet', '.pq']:
            file_type = "parquet"
            read_func = f"read_parquet('{file_path}')"
        else:
            raise ValueError(f"Unsupported file type: {suffix}. Use .csv or .parquet")

        # Create view with optional sampling
        if sample_size:
            view_sql = f"CREATE VIEW {alias} AS SELECT * FROM {read_func} LIMIT {sample_size}"
        else:
            view_sql = f"CREATE VIEW {alias} AS SELECT * FROM {read_func}"

        self._conn.execute(view_sql)

        # Get row count
        row_count = self._conn.execute(f"SELECT COUNT(*) FROM {alias}").fetchone()[0]

        # Get column information
        columns_info = self._conn.execute(f"DESCRIBE SELECT * FROM {alias}").fetchall()
        column_names = [col[0] for col in columns_info]
        column_types = {col[0]: col[1] for col in columns_info}

        # Create registered source
        source = RegisteredSource(
            alias=alias,
            file_path=str(path.absolute()),
            file_type=file_type,
            registered_at=datetime.now(),
            row_count=row_count,
            column_names=column_names,
            column_types=column_types,
            metadata=metadata or {},
        )

        self._sources[alias] = source
        return source

    def get_source(self, alias: str) -> RegisteredSource | None:
        """Retrieve a registered source by alias."""
        return self._sources.get(alias)

    def list_sources(self) -> list[RegisteredSource]:
        """Return all registered sources."""
        return list(self._sources.values())

    def has_source(self, alias: str) -> bool:
        """Check if a source is registered."""
        return alias in self._sources

    def unregister_source(self, alias: str) -> bool:
        """
        Remove a source from the registry.

        Returns:
            True if source was removed, False if not found
        """
        if alias not in self._sources:
            return False

        # Drop the view
        self._conn.execute(f"DROP VIEW IF EXISTS {alias}")
        del self._sources[alias]
        return True
