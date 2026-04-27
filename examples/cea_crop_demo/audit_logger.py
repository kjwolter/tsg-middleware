"""
TSG Audit Logger — CEA Crop Demo

Creates immutable audit records for every TSG-governed generation.
Each record captures the query, coverage check result, sources used,
consensus state, governance rules applied, and the final output.
"""

from __future__ import annotations
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional


class AuditLogger:
    """
    SQLite-backed audit logger.  Every :meth:`log` call writes a single
    immutable row.  The table is append-only by design — there are no
    UPDATE or DELETE operations.
    """

    CREATE_TABLE = """
    CREATE TABLE IF NOT EXISTS tsg_audit (
        audit_id        TEXT PRIMARY KEY,
        timestamp       TEXT NOT NULL,
        user_query      TEXT NOT NULL,
        coverage_score  REAL,
        confidence_tag  TEXT,
        sources_used    TEXT,          -- JSON array
        conflicts       TEXT,          -- JSON array
        consensus_value REAL,
        governance_hash TEXT,          -- SHA-256 of injected rules
        llm_provider    TEXT,
        llm_response    TEXT,
        metadata        TEXT           -- JSON object for extensibility
    );
    """

    def __init__(self, db_path: str | Path = "tsg_audit.db"):
        self.db_path = Path(db_path)
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.execute(self.CREATE_TABLE)
        self._conn.commit()

    def log(
        self,
        user_query: str,
        coverage_score: float = 0.0,
        confidence_tag: str = "UNKNOWN",
        sources_used: list | None = None,
        conflicts: list | None = None,
        consensus_value: float | None = None,
        governance_hash: str = "",
        llm_provider: str = "none",
        llm_response: str = "",
        metadata: Dict[str, Any] | None = None,
    ) -> str:
        """
        Write an audit record.  Returns the generated ``audit_id``.
        """
        audit_id = str(uuid.uuid4())
        ts = datetime.now(timezone.utc).isoformat()

        self._conn.execute(
            """
            INSERT INTO tsg_audit (
                audit_id, timestamp, user_query,
                coverage_score, confidence_tag,
                sources_used, conflicts,
                consensus_value, governance_hash,
                llm_provider, llm_response, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                audit_id,
                ts,
                user_query,
                coverage_score,
                confidence_tag,
                json.dumps(sources_used or []),
                json.dumps(conflicts or []),
                consensus_value,
                governance_hash,
                llm_provider,
                llm_response,
                json.dumps(metadata or {}),
            ),
        )
        self._conn.commit()
        return audit_id

    def get_record(self, audit_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a single audit record by ID."""
        cur = self._conn.execute(
            "SELECT * FROM tsg_audit WHERE audit_id = ?", (audit_id,)
        )
        row = cur.fetchone()
        if row is None:
            return None
        cols = [d[0] for d in cur.description]
        return dict(zip(cols, row))

    def recent(self, n: int = 10) -> list[Dict[str, Any]]:
        """Return the *n* most recent audit records."""
        cur = self._conn.execute(
            "SELECT * FROM tsg_audit ORDER BY timestamp DESC LIMIT ?", (n,)
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]

    def close(self):
        self._conn.close()
