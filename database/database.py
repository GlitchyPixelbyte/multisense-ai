"""Lightweight SQLite database manager for MultiSense AI local persistence."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Optional

from config.settings import get_settings


class DatabaseManager:
    """Manages SQLite schema initialization and parameterized connection lifecycle."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = Path(db_path) if db_path else get_settings().database_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path), timeout=15.0)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("PRAGMA foreign_keys = ON;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_schema(self) -> None:
        """Create normalized tables for analyses, human validations, and prompt comparisons."""
        with self.connection() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS analyses (
                    analysis_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    input_type TEXT NOT NULL,
                    file_name TEXT NOT NULL,
                    document_type TEXT NOT NULL,
                    prompt_version TEXT NOT NULL,
                    prompt_label TEXT NOT NULL,
                    model_used TEXT NOT NULL,
                    analysis_mode TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    overall_confidence TEXT NOT NULL,
                    processing_time_ms INTEGER NOT NULL DEFAULT 0,
                    ocr_used INTEGER NOT NULL DEFAULT 0,
                    extraction_status TEXT NOT NULL DEFAULT 'complete',
                    result_json TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_analyses_created_at
                    ON analyses(created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_analyses_input_type
                    ON analyses(input_type);

                CREATE TABLE IF NOT EXISTS validations (
                    validation_id TEXT PRIMARY KEY,
                    analysis_id TEXT NOT NULL UNIQUE,
                    test_case_id TEXT,
                    file_name TEXT NOT NULL,
                    input_type TEXT NOT NULL,
                    validation_status TEXT NOT NULL,
                    manual_accuracy_pct REAL,
                    reviewed_items_count INTEGER NOT NULL DEFAULT 0,
                    correct_items_count INTEGER NOT NULL DEFAULT 0,
                    record_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (analysis_id) REFERENCES analyses(analysis_id) ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_validations_test_case_id
                    ON validations(test_case_id);

                CREATE TABLE IF NOT EXISTS prompt_comparisons (
                    comparison_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    input_type TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    model_used TEXT NOT NULL,
                    comparison_json TEXT NOT NULL
                );
                """
            )
