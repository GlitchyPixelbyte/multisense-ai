"""History, statistics, validation persistence, and cleanup manager."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from config.settings import get_settings
from database.database import DatabaseManager
from modules.output_validator import compute_manual_validation_metrics
from modules.schemas import AnalysisResult, PromptComparisonEntry, ValidationRecord


class HistoryManager:
    """High-level interface for storing, querying, and clearing MultiSense AI records."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db = DatabaseManager(db_path=db_path)

    # ------------------------------------------------------------------
    # Analyses CRUD
    # ------------------------------------------------------------------
    def save_analysis(self, result: AnalysisResult) -> str:
        """Persist a validated AnalysisResult into SQLite."""
        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO analyses (
                    analysis_id, created_at, input_type, file_name, document_type,
                    prompt_version, prompt_label, model_used, analysis_mode, summary,
                    overall_confidence, processing_time_ms, ocr_used, extraction_status,
                    result_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(analysis_id) DO UPDATE SET
                    created_at = excluded.created_at,
                    input_type = excluded.input_type,
                    file_name = excluded.file_name,
                    document_type = excluded.document_type,
                    prompt_version = excluded.prompt_version,
                    prompt_label = excluded.prompt_label,
                    model_used = excluded.model_used,
                    analysis_mode = excluded.analysis_mode,
                    summary = excluded.summary,
                    overall_confidence = excluded.overall_confidence,
                    processing_time_ms = excluded.processing_time_ms,
                    ocr_used = excluded.ocr_used,
                    extraction_status = excluded.extraction_status,
                    result_json = excluded.result_json
                """,
                (
                    result.analysis_id,
                    result.created_at,
                    result.input_type,
                    result.file_name,
                    result.document_type,
                    result.prompt_version,
                    result.prompt_label,
                    result.model_used,
                    result.analysis_mode,
                    result.summary,
                    result.overall_confidence,
                    int(result.processing_time_ms),
                    1 if result.ocr_used else 0,
                    result.extraction_status,
                    result.model_dump_json(),
                ),
            )
        return result.analysis_id

    def get_analysis(self, analysis_id: str) -> Optional[AnalysisResult]:
        """Fetch a single AnalysisResult by ID."""
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT result_json FROM analyses WHERE analysis_id = ?",
                (analysis_id,),
            ).fetchone()
        if not row:
            return None
        return AnalysisResult.model_validate_json(row["result_json"])

    def list_analyses(
        self,
        input_type: Optional[str] = None,
        search_query: Optional[str] = None,
        limit: int = 200,
    ) -> List[AnalysisResult]:
        """List stored analyses newest-first with optional modality and text filters."""
        clauses: List[str] = []
        params: List[Any] = []

        if input_type and input_type != "all":
            clauses.append("input_type = ?")
            params.append(input_type)

        if search_query and search_query.strip():
            pattern = f"%{search_query.strip()}%"
            clauses.append("(file_name LIKE ? OR document_type LIKE ? OR summary LIKE ?)")
            params.extend([pattern, pattern, pattern])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"SELECT result_json FROM analyses {where_sql} ORDER BY created_at DESC LIMIT ?"
        params.append(int(limit))

        with self.db.connection() as conn:
            rows = conn.execute(sql, tuple(params)).fetchall()

        return [AnalysisResult.model_validate_json(row["result_json"]) for row in rows]

    def delete_analysis(self, analysis_id: str) -> bool:
        """Delete a single analysis (cascades to its validation record)."""
        with self.db.connection() as conn:
            cursor = conn.execute(
                "DELETE FROM analyses WHERE analysis_id = ?",
                (analysis_id,),
            )
            return cursor.rowcount > 0

    def clear_all_history(self, clear_exports: bool = False) -> Dict[str, int]:
        """Delete all history records and optionally clean generated files in `exports/`."""
        with self.db.connection() as conn:
            analyses_deleted = conn.execute("DELETE FROM analyses").rowcount
            validations_deleted = conn.execute("DELETE FROM validations").rowcount
            comparisons_deleted = conn.execute("DELETE FROM prompt_comparisons").rowcount

        exports_deleted = 0
        if clear_exports:
            exports_dir = get_settings().exports_dir
            if exports_dir.exists():
                for path in exports_dir.iterdir():
                    if path.is_file() and path.name != ".gitkeep":
                        path.unlink(missing_ok=True)
                        exports_deleted += 1

        return {
            "analyses_deleted": analyses_deleted,
            "validations_deleted": validations_deleted,
            "comparisons_deleted": comparisons_deleted,
            "exports_deleted": exports_deleted,
        }

    # ------------------------------------------------------------------
    # Validations CRUD
    # ------------------------------------------------------------------
    def save_validation(self, record: ValidationRecord) -> str:
        """Persist a manual validation audit record and recalculate verified stats."""
        status, accuracy_pct, reviewed_cnt, correct_cnt = compute_manual_validation_metrics(
            record.item_verdicts
        )
        record.validation_status = status
        record.manual_accuracy_pct = accuracy_pct
        record.updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO validations (
                    validation_id, analysis_id, test_case_id, file_name, input_type,
                    validation_status, manual_accuracy_pct, reviewed_items_count,
                    correct_items_count, record_json, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(analysis_id) DO UPDATE SET
                    validation_id = excluded.validation_id,
                    test_case_id = excluded.test_case_id,
                    file_name = excluded.file_name,
                    input_type = excluded.input_type,
                    validation_status = excluded.validation_status,
                    manual_accuracy_pct = excluded.manual_accuracy_pct,
                    reviewed_items_count = excluded.reviewed_items_count,
                    correct_items_count = excluded.correct_items_count,
                    record_json = excluded.record_json,
                    updated_at = excluded.updated_at
                """,
                (
                    record.validation_id,
                    record.analysis_id,
                    record.test_case_id,
                    record.file_name,
                    record.input_type,
                    record.validation_status,
                    record.manual_accuracy_pct,
                    reviewed_cnt,
                    correct_cnt,
                    record.model_dump_json(),
                    record.updated_at,
                ),
            )

        # Also sync human item verification statuses back into the stored AnalysisResult JSON.
        analysis = self.get_analysis(record.analysis_id)
        if analysis:
            for idx, item in enumerate(analysis.key_information):
                if idx in record.item_verdicts:
                    # Bypass initial AI-only validator using model_copy
                    analysis.key_information[idx] = item.model_copy(
                        update={"verification_status": record.item_verdicts[idx]}
                    )
            self.save_analysis(analysis)

        return record.validation_id

    def get_validation_for_analysis(self, analysis_id: str) -> Optional[ValidationRecord]:
        with self.db.connection() as conn:
            row = conn.execute(
                "SELECT record_json FROM validations WHERE analysis_id = ?",
                (analysis_id,),
            ).fetchone()
        if not row:
            return None
        return ValidationRecord.model_validate_json(row["record_json"])

    def list_validations(self) -> List[ValidationRecord]:
        with self.db.connection() as conn:
            rows = conn.execute(
                "SELECT record_json FROM validations ORDER BY updated_at DESC"
            ).fetchall()
        return [ValidationRecord.model_validate_json(row["record_json"]) for row in rows]

    # ------------------------------------------------------------------
    # Prompt Comparisons CRUD
    # ------------------------------------------------------------------
    def save_prompt_comparison(
        self,
        input_type: str,
        source_name: str,
        model_used: str,
        entries: List[PromptComparisonEntry],
    ) -> str:
        comparison_id = uuid4().hex[:12]
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        payload = [entry.model_dump() for entry in entries]

        with self.db.connection() as conn:
            conn.execute(
                """
                INSERT INTO prompt_comparisons (
                    comparison_id, created_at, input_type, source_name, model_used, comparison_json
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    comparison_id,
                    created_at,
                    input_type,
                    source_name,
                    model_used,
                    json.dumps(payload),
                ),
            )
        return comparison_id

    def list_prompt_comparisons(self, limit: int = 20) -> List[Dict[str, Any]]:
        with self.db.connection() as conn:
            rows = conn.execute(
                """
                SELECT comparison_id, created_at, input_type, source_name, model_used, comparison_json
                FROM prompt_comparisons
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
        results: List[Dict[str, Any]] = []
        for row in rows:
            results.append(
                {
                    "comparison_id": row["comparison_id"],
                    "created_at": row["created_at"],
                    "input_type": row["input_type"],
                    "source_name": row["source_name"],
                    "model_used": row["model_used"],
                    "entries": [
                        PromptComparisonEntry.model_validate(item)
                        for item in json.loads(row["comparison_json"])
                    ],
                }
            )
        return results

    # ------------------------------------------------------------------
    # Dashboard Analytics (100% computed from actual stored rows)
    # ------------------------------------------------------------------
    def get_dashboard_stats(self) -> Dict[str, Any]:
        """Compute real dashboard statistics directly from stored SQLite data."""
        with self.db.connection() as conn:
            counts_rows = conn.execute(
                "SELECT input_type, COUNT(*) AS cnt FROM analyses GROUP BY input_type"
            ).fetchall()
            total_row = conn.execute("SELECT COUNT(*) AS cnt FROM analyses").fetchone()
            avg_ms_row = conn.execute(
                "SELECT AVG(processing_time_ms) AS avg_ms FROM analyses"
            ).fetchone()
            recent_rows = conn.execute(
                """
                SELECT analysis_id, created_at, input_type, file_name, document_type,
                       prompt_version, model_used, overall_confidence, processing_time_ms
                FROM analyses
                ORDER BY created_at DESC
                LIMIT 10
                """
            ).fetchall()
            activity_rows = conn.execute(
                """
                SELECT substr(created_at, 1, 10) AS day, input_type, COUNT(*) AS cnt
                FROM analyses
                GROUP BY substr(created_at, 1, 10), input_type
                ORDER BY day ASC
                """
            ).fetchall()
            val_rows = conn.execute(
                "SELECT validation_status, COUNT(*) AS cnt FROM validations GROUP BY validation_status"
            ).fetchall()

        by_type = {"image": 0, "text": 0, "document": 0}
        for row in counts_rows:
            if row["input_type"] in by_type:
                by_type[row["input_type"]] = int(row["cnt"])

        val_counts = {row["validation_status"]: int(row["cnt"]) for row in val_rows}

        return {
            "total_analyses": int(total_row["cnt"]) if total_row else 0,
            "images_processed": by_type["image"],
            "documents_processed": by_type["document"],
            "text_processed": by_type["text"],
            "avg_processing_time_ms": round(float(avg_ms_row["avg_ms"] or 0.0), 1)
            if avg_ms_row
            else 0.0,
            "input_distribution": by_type,
            "recent_activity": [dict(r) for r in recent_rows],
            "daily_activity": [dict(r) for r in activity_rows],
            "validation_counts": val_counts,
        }
