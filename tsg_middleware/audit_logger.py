import json
import sqlite3
from datetime import datetime
from typing import List, Any


class AuditLogger:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tsg_audit (
                id INTEGER PRIMARY KEY,
                timestamp TEXT,
                prompt TEXT,
                response TEXT,
                coverage_score REAL,
                confidence TEXT,
                sources TEXT
            )
        """)
        conn.commit()
        conn.close()

    def log(self, prompt: str, response: str, coverage_score: float,
            confidence: str, sources: List[str], timestamp: datetime):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO tsg_audit (timestamp, prompt, response, coverage_score, confidence, sources)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (timestamp.isoformat(), prompt, response, coverage_score,
              confidence, json.dumps(sources)))
        conn.commit()
        conn.close()
