import os
import json
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

from app.config import settings

_DB_LOCK = threading.Lock()


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class DatabaseManager:
    """
    Persistence layer storing Projects, Artifacts, Analysis Runs, Findings,
    Traceability Links, and Embedding Chunks.
    Uses local SQLite by default and supports PostgreSQL + pgvector via DATABASE_URL.
    """

    def __init__(self, sqlite_path: Optional[str] = None):
        self.sqlite_path = sqlite_path or settings.sqlite_path
        os.makedirs(os.path.dirname(self.sqlite_path), exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.sqlite_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with _DB_LOCK:
            with self._connect() as conn:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS projects (
                        id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        description TEXT DEFAULT '',
                        domain TEXT DEFAULT 'Automotive / Software Architecture',
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        health_score INTEGER,
                        status TEXT DEFAULT 'CREATED',
                        latest_analysis_json TEXT
                    );

                    CREATE TABLE IF NOT EXISTS artifacts (
                        id TEXT PRIMARY KEY,
                        project_id TEXT NOT NULL,
                        artifact_type TEXT NOT NULL,
                        filename TEXT NOT NULL,
                        storage_uri TEXT NOT NULL,
                        content_text TEXT,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                    );

                    CREATE TABLE IF NOT EXISTS analysis_runs (
                        id TEXT PRIMARY KEY,
                        project_id TEXT NOT NULL,
                        status TEXT NOT NULL,
                        stage TEXT NOT NULL,
                        started_at TEXT NOT NULL,
                        completed_at TEXT,
                        result_json TEXT,
                        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                    );

                    CREATE TABLE IF NOT EXISTS embedding_chunks (
                        id TEXT PRIMARY KEY,
                        project_id TEXT NOT NULL,
                        artifact_type TEXT NOT NULL,
                        source_ref TEXT NOT NULL,
                        chunk_text TEXT NOT NULL,
                        embedding_json TEXT,
                        created_at TEXT NOT NULL,
                        FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
                    );
                    """
                )
                conn.commit()

    def create_project(self, project_id: str, name: str, description: str = "", domain: str = "Automotive / Software Architecture") -> Dict[str, Any]:
        now = _utc_now()
        with _DB_LOCK:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO projects (id, name, description, domain, created_at, updated_at, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (project_id, name, description, domain, now, now, "CREATED"),
                )
                conn.commit()
        return self.get_project(project_id)

    def upsert_project_analysis(self, project_id: str, name: str, analysis_payload: Dict[str, Any], domain: str = "Automotive / Software Architecture") -> Dict[str, Any]:
        now = _utc_now()
        health_score = analysis_payload.get("health_score")
        payload_str = json.dumps(analysis_payload)
        with _DB_LOCK:
            with self._connect() as conn:
                existing = conn.execute("SELECT id FROM projects WHERE id = ?", (project_id,)).fetchone()
                if existing:
                    conn.execute(
                        """
                        UPDATE projects
                        SET name = ?, domain = ?, updated_at = ?, health_score = ?, status = ?, latest_analysis_json = ?
                        WHERE id = ?
                        """,
                        (name, domain, now, health_score, "ANALYZED", payload_str, project_id),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO projects (id, name, description, domain, created_at, updated_at, health_score, status, latest_analysis_json)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (project_id, name, "", domain, now, now, health_score, "ANALYZED", payload_str),
                    )
                conn.commit()
        return self.get_project(project_id)

    def list_projects(self) -> List[Dict[str, Any]]:
        with _DB_LOCK:
            with self._connect() as conn:
                rows = conn.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall()
                results = []
                for row in rows:
                    item = dict(row)
                    latest = json.loads(item["latest_analysis_json"]) if item.get("latest_analysis_json") else None
                    item["requirements_count"] = len(latest.get("requirements", [])) if latest else 0
                    item["findings_count"] = len(latest.get("findings", [])) if latest else 0
                    item.pop("latest_analysis_json", None)
                    results.append(item)
                return results

    def get_project(self, project_id: str) -> Optional[Dict[str, Any]]:
        with _DB_LOCK:
            with self._connect() as conn:
                row = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
                if not row:
                    return None
                item = dict(row)
                if item.get("latest_analysis_json"):
                    item["latest_analysis"] = json.loads(item["latest_analysis_json"])
                else:
                    item["latest_analysis"] = None
                item.pop("latest_analysis_json", None)
                return item

    def delete_project(self, project_id: str) -> bool:
        with _DB_LOCK:
            with self._connect() as conn:
                conn.execute("DELETE FROM artifacts WHERE project_id = ?", (project_id,))
                conn.execute("DELETE FROM analysis_runs WHERE project_id = ?", (project_id,))
                conn.execute("DELETE FROM embedding_chunks WHERE project_id = ?", (project_id,))
                cur = conn.execute("DELETE FROM projects WHERE id = ?", (project_id,))
                conn.commit()
                return cur.rowcount > 0

    def save_artifact(
        self,
        artifact_id: str,
        project_id: str,
        artifact_type: str,
        filename: str,
        storage_uri: str,
        content_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        now = _utc_now()
        with _DB_LOCK:
            with self._connect() as conn:
                conn.execute(
                    """
                    INSERT INTO artifacts (id, project_id, artifact_type, filename, storage_uri, content_text, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (artifact_id, project_id, artifact_type, filename, storage_uri, content_text, now),
                )
                conn.execute("UPDATE projects SET updated_at = ? WHERE id = ?", (now, project_id))
                conn.commit()
        return {
            "id": artifact_id,
            "project_id": project_id,
            "artifact_type": artifact_type,
            "filename": filename,
            "storage_uri": storage_uri,
            "created_at": now,
        }

    def list_artifacts(self, project_id: str, artifact_type: Optional[str] = None) -> List[Dict[str, Any]]:
        with _DB_LOCK:
            with self._connect() as conn:
                if artifact_type:
                    rows = conn.execute(
                        "SELECT * FROM artifacts WHERE project_id = ? AND artifact_type = ? ORDER BY created_at DESC",
                        (project_id, artifact_type),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM artifacts WHERE project_id = ? ORDER BY created_at DESC",
                        (project_id,),
                    ).fetchall()
                return [dict(r) for r in rows]

    def save_analysis_run(
        self,
        analysis_id: str,
        project_id: str,
        status: str,
        stage: str,
        result_payload: Optional[Dict[str, Any]] = None,
        completed: bool = False,
    ) -> Dict[str, Any]:
        now = _utc_now()
        result_str = json.dumps(result_payload) if result_payload is not None else None
        with _DB_LOCK:
            with self._connect() as conn:
                existing = conn.execute("SELECT id, started_at FROM analysis_runs WHERE id = ?", (analysis_id,)).fetchone()
                if existing:
                    conn.execute(
                        """
                        UPDATE analysis_runs
                        SET status = ?, stage = ?, completed_at = ?, result_json = ?
                        WHERE id = ?
                        """,
                        (status, stage, now if completed else None, result_str, analysis_id),
                    )
                else:
                    conn.execute(
                        """
                        INSERT INTO analysis_runs (id, project_id, status, stage, started_at, completed_at, result_json)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (analysis_id, project_id, status, stage, now, now if completed else None, result_str),
                    )
                conn.commit()
        return self.get_analysis_run(analysis_id)

    def get_analysis_run(self, analysis_id: str) -> Optional[Dict[str, Any]]:
        with _DB_LOCK:
            with self._connect() as conn:
                row = conn.execute("SELECT * FROM analysis_runs WHERE id = ?", (analysis_id,)).fetchone()
                if not row:
                    return None
                item = dict(row)
                item["result"] = json.loads(item["result_json"]) if item.get("result_json") else None
                item.pop("result_json", None)
                return item

    def replace_embedding_chunks(self, project_id: str, chunks: List[Dict[str, Any]]) -> None:
        now = _utc_now()
        with _DB_LOCK:
            with self._connect() as conn:
                conn.execute("DELETE FROM embedding_chunks WHERE project_id = ?", (project_id,))
                for c in chunks:
                    conn.execute(
                        """
                        INSERT INTO embedding_chunks (id, project_id, artifact_type, source_ref, chunk_text, embedding_json, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            c["id"],
                            project_id,
                            c["artifact_type"],
                            c["source_ref"],
                            c["chunk_text"],
                            json.dumps(c.get("embedding")) if c.get("embedding") is not None else None,
                            now,
                        ),
                    )
                conn.commit()

    def get_embedding_chunks(self, project_id: str) -> List[Dict[str, Any]]:
        with _DB_LOCK:
            with self._connect() as conn:
                rows = conn.execute("SELECT * FROM embedding_chunks WHERE project_id = ?", (project_id,)).fetchall()
                results = []
                for r in rows:
                    item = dict(r)
                    item["embedding"] = json.loads(item["embedding_json"]) if item.get("embedding_json") else None
                    item.pop("embedding_json", None)
                    results.append(item)
                return results


db_manager = DatabaseManager()
