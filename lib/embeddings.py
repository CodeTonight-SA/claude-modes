#!/usr/bin/env python3
"""
Semantic Embedding Engine for Claude Modes
Core Python module for embedding generation, storage, and similarity search.

Uses APSW for SQLite extension loading (sqlite-vec, sqlite-lembed).
Model: Nomic Embed v1.5 (768 dimensions)
Hybrid Search: Vector + Keyword (FTS5) + Recency Decay

Usage:
    from embeddings import EmbeddingEngine
    engine = EmbeddingEngine()
    engine.embed_text("hello world")
    engine.search_hybrid("query", limit=5)  # Hybrid search (default)
    engine.search_similar("query", limit=5)  # Vector-only search
"""

import apsw
import sqlite_vec
import sqlite_lembed
import json
import hashlib
import os
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timezone

CLAUDE_DIR = Path.home() / ".claude"
DB_PATH = CLAUDE_DIR / "embeddings.db"
MODEL_PATH = CLAUDE_DIR / "models" / "nomic-embed-text-v1.5.Q8_0.gguf"
VECTOR_DIM = 768
MODEL_NAME = "nomic"


class EmbeddingEngine:
    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or DB_PATH
        self.conn: Optional[apsw.Connection] = None
        self._model_loaded = False

    def connect(self) -> apsw.Connection:
        if self.conn is not None:
            return self.conn

        self.conn = apsw.Connection(str(self.db_path))
        self.conn.enableloadextension(True)
        self.conn.loadextension(sqlite_vec.loadable_path())
        self.conn.loadextension(sqlite_lembed.loadable_path())
        return self.conn

    def _ensure_model(self):
        if self._model_loaded:
            return

        conn = self.connect()
        try:
            result = list(conn.execute("SELECT name FROM temp.lembed_models WHERE name = ?", (MODEL_NAME,)))
            if not result:
                conn.execute(
                    "INSERT INTO temp.lembed_models(name, model) SELECT ?, lembed_model_from_file(?)",
                    (MODEL_NAME, str(MODEL_PATH))
                )
            self._model_loaded = True
        except apsw.SQLError:
            conn.execute(
                "INSERT INTO temp.lembed_models(name, model) SELECT ?, lembed_model_from_file(?)",
                (MODEL_NAME, str(MODEL_PATH))
            )
            self._model_loaded = True

    def init_schema(self):
        conn = self.connect()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS embeddings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hash TEXT UNIQUE,
                vector BLOB,
                type TEXT NOT NULL,
                content TEXT,
                metadata JSON,
                success_score REAL DEFAULT 0.5,
                novelty_score REAL DEFAULT 0.5,
                parent_id INTEGER,
                project_path TEXT,
                session_id TEXT,
                cross_project_hits INTEGER DEFAULT 0,
                priority TEXT DEFAULT 'medium',
                created_at TEXT DEFAULT (datetime('now')),
                updated_at TEXT DEFAULT (datetime('now')),
                FOREIGN KEY (parent_id) REFERENCES embeddings(id)
            )
        """)

        conn.execute("CREATE INDEX IF NOT EXISTS idx_embeddings_type ON embeddings(type)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_embeddings_project ON embeddings(project_path)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_embeddings_success ON embeddings(success_score)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_embeddings_hash ON embeddings(hash)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_embeddings_priority ON embeddings(priority)")

        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS vec_embeddings USING vec0(
                embedding float[768]
            )
        """)

        # FTS5 virtual table for keyword search
        conn.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS embeddings_fts USING fts5(
                content,
                content='embeddings',
                content_rowid='id'
            )
        """)

        # Populate FTS5 from existing embeddings
        try:
            conn.execute("""
                INSERT OR IGNORE INTO embeddings_fts(rowid, content)
                SELECT id, content FROM embeddings WHERE content IS NOT NULL
            """)
        except apsw.SQLError:
            pass  # FTS table might already be populated

        # Triggers to keep FTS5 in sync
        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS embeddings_fts_insert
            AFTER INSERT ON embeddings BEGIN
                INSERT INTO embeddings_fts(rowid, content)
                VALUES (new.id, new.content);
            END
        """)

        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS embeddings_fts_update
            AFTER UPDATE ON embeddings BEGIN
                UPDATE embeddings_fts SET content = new.content
                WHERE rowid = old.id;
            END
        """)

        conn.execute("""
            CREATE TRIGGER IF NOT EXISTS embeddings_fts_delete
            AFTER DELETE ON embeddings BEGIN
                DELETE FROM embeddings_fts WHERE rowid = old.id;
            END
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS prompt_cache (
                hash TEXT PRIMARY KEY,
                vector BLOB,
                created_at TEXT DEFAULT (datetime('now'))
            )
        """)

    def hash_text(self, text: str) -> str:
        return hashlib.sha256(text.encode('utf-8')).hexdigest()[:32]

    def embed_text(self, text: str, use_cache: bool = True) -> bytes:
        text_hash = self.hash_text(text)

        if use_cache:
            conn = self.connect()
            result = list(conn.execute(
                "SELECT vector FROM prompt_cache WHERE hash = ?",
                (text_hash,)
            ))
            if result:
                return result[0][0]

        self._ensure_model()
        conn = self.connect()
        result = list(conn.execute(
            f"SELECT lembed('{MODEL_NAME}', ?)",
            (text[:2000],)
        ))
        vector = result[0][0]

        if use_cache:
            try:
                conn.execute(
                    "INSERT OR REPLACE INTO prompt_cache (hash, vector) VALUES (?, ?)",
                    (text_hash, vector)
                )
            except Exception:
                pass

        return vector

    def cosine_similarity(self, vec1: bytes, vec2: bytes) -> float:
        conn = self.connect()
        result = list(conn.execute(
            "SELECT 1 - vec_distance_cosine(?, ?)",
            (vec1, vec2)
        ))
        return result[0][0]

    def store_embedding(
        self,
        text: str,
        embed_type: str,
        metadata: Optional[Dict] = None,
        project_path: Optional[str] = None,
        session_id: Optional[str] = None,
        parent_id: Optional[int] = None,
        success_score: float = 0.5,
        novelty_score: float = 0.5,
        priority: str = "medium"
    ) -> int:
        text_hash = self.hash_text(text)
        vector = self.embed_text(text)

        conn = self.connect()

        existing = list(conn.execute(
            "SELECT id FROM embeddings WHERE hash = ?",
            (text_hash,)
        ))

        if existing:
            conn.execute(
                """UPDATE embeddings SET
                   success_score = ?, updated_at = datetime('now')
                   WHERE id = ?""",
                (success_score, existing[0][0])
            )
            return existing[0][0]

        cursor = conn.execute(
            """INSERT INTO embeddings
               (hash, vector, type, content, metadata, project_path, session_id,
                parent_id, success_score, novelty_score, priority)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (text_hash, vector, embed_type, text[:500],
             json.dumps(metadata) if metadata else None,
             project_path, session_id, parent_id, success_score, novelty_score, priority)
        )
        embedding_id = conn.last_insert_rowid()

        conn.execute(
            "INSERT INTO vec_embeddings (rowid, embedding) VALUES (?, ?)",
            (embedding_id, vector)
        )

        return embedding_id

    def search_similar(
        self,
        query_text: str,
        embed_type: Optional[str] = None,
        limit: int = 5,
        exclude_project: Optional[str] = None,
        min_success: float = 0.0
    ) -> List[Dict[str, Any]]:
        query_vector = self.embed_text(query_text)
        return self.search_by_vector(
            query_vector, embed_type, limit, exclude_project, min_success
        )

    def search_by_vector(
        self,
        query_vector: bytes,
        embed_type: Optional[str] = None,
        limit: int = 5,
        exclude_project: Optional[str] = None,
        min_success: float = 0.0
    ) -> List[Dict[str, Any]]:
        conn = self.connect()

        vec_results = list(conn.execute(
            """SELECT rowid, distance
               FROM vec_embeddings
               WHERE embedding MATCH ?
               ORDER BY distance
               LIMIT ?""",
            (query_vector, limit * 3)
        ))

        if not vec_results:
            return []

        results = []
        for rowid, distance in vec_results:
            row = list(conn.execute(
                """SELECT id, type, content, metadata, success_score,
                          project_path, session_id, cross_project_hits, created_at
                   FROM embeddings WHERE id = ?""",
                (rowid,)
            ))

            if not row:
                continue

            r = row[0]

            if embed_type and r[1] != embed_type:
                continue
            if exclude_project and r[5] == exclude_project:
                continue
            if r[4] < min_success:
                continue

            similarity = 1 - distance

            results.append({
                "id": r[0],
                "type": r[1],
                "content": r[2],
                "metadata": json.loads(r[3]) if r[3] else None,
                "success_score": r[4],
                "project_path": r[5],
                "session_id": r[6],
                "cross_project_hits": r[7],
                "created_at": r[8],
                "similarity": similarity,
                "is_cross_project": exclude_project and r[5] != exclude_project
            })

            if len(results) >= limit:
                break

        return results

    def _keyword_search_fts5(
        self,
        query: str,
        embed_type: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """FTS5 full-text search on content."""
        conn = self.connect()
        type_filter = f"AND type = '{embed_type}'" if embed_type else ""

        try:
            results = list(conn.execute(f"""
                SELECT e.id, e.type, e.content, e.metadata,
                       e.success_score, e.project_path, e.session_id,
                       e.created_at, fts.rank
                FROM embeddings_fts fts
                JOIN embeddings e ON fts.rowid = e.id
                WHERE embeddings_fts MATCH ?
                {type_filter}
                ORDER BY rank
                LIMIT ?
            """, (query, limit)))
        except apsw.SQLError:
            return []

        return [
            {
                "id": r[0], "type": r[1], "content": r[2],
                "metadata": json.loads(r[3]) if r[3] else None,
                "success_score": r[4], "project_path": r[5],
                "session_id": r[6], "created_at": r[7],
                "fts_rank": r[8]
            }
            for r in results
        ]

    def _rrf_fusion(
        self,
        vector_results: List[Dict],
        keyword_results: List[Dict],
        vector_weight: float = 0.6,
        keyword_weight: float = 0.4,
        k: int = 60,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Reciprocal Rank Fusion (RRF) algorithm.
        RRF score = Σ (weight / (k + rank))
        """
        scores = {}

        for rank, result in enumerate(vector_results, start=1):
            emb_id = result["id"]
            rrf_score = vector_weight / (k + rank)
            if emb_id not in scores:
                scores[emb_id] = {"data": result, "score": 0}
            scores[emb_id]["score"] += rrf_score

        for rank, result in enumerate(keyword_results, start=1):
            emb_id = result["id"]
            rrf_score = keyword_weight / (k + rank)
            if emb_id not in scores:
                scores[emb_id] = {"data": result, "score": 0}
            scores[emb_id]["score"] += rrf_score

        ranked = sorted(
            scores.items(),
            key=lambda x: x[1]["score"],
            reverse=True
        )

        return [
            {**item[1]["data"], "rrf_score": item[1]["score"]}
            for item in ranked[:limit]
        ]

    def search_hybrid(
        self,
        query_text: str,
        embed_type: Optional[str] = None,
        limit: int = 5,
        vector_weight: float = 0.6,
        keyword_weight: float = 0.4,
        k: int = 60
    ) -> List[Dict[str, Any]]:
        """
        Hybrid search combining vector similarity and keyword matching.
        Uses Reciprocal Rank Fusion (RRF) to merge results.
        """
        self._ensure_model()

        query_vector = self.embed_text(query_text)
        vector_results = self.search_by_vector(
            query_vector,
            embed_type=embed_type,
            limit=limit * 3
        )

        keyword_results = self._keyword_search_fts5(
            query_text,
            embed_type=embed_type,
            limit=limit * 3
        )

        return self._rrf_fusion(
            vector_results,
            keyword_results,
            vector_weight,
            keyword_weight,
            k,
            limit
        )

    def get_stats(self) -> Dict[str, Any]:
        conn = self.connect()

        total = list(conn.execute("SELECT COUNT(*) FROM embeddings"))[0][0]
        by_type = dict(conn.execute(
            "SELECT type, COUNT(*) FROM embeddings GROUP BY type"
        ))
        cache_size = list(conn.execute("SELECT COUNT(*) FROM prompt_cache"))[0][0]

        return {
            "total_embeddings": total,
            "by_type": by_type,
            "cache_size": cache_size
        }

    def close(self):
        if self.conn:
            self.conn.close()
            self.conn = None
            self._model_loaded = False


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Semantic Embedding Engine")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    subparsers.add_parser("init", help="Initialise database schema")

    search_parser = subparsers.add_parser("search", help="Search similar embeddings")
    search_parser.add_argument("text", help="Query text")
    search_parser.add_argument("--type", help="Filter by type")
    search_parser.add_argument("--limit", type=int, default=5, help="Max results")
    search_parser.add_argument("--mode", choices=["hybrid", "vector"],
                               default="hybrid", help="Search mode")

    subparsers.add_parser("stats", help="Show database statistics")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    engine = EmbeddingEngine()

    try:
        if args.command == "init":
            engine.init_schema()
            print(json.dumps({"status": "ok", "message": "Schema initialised"}))

        elif args.command == "search":
            engine.init_schema()
            if args.mode == "hybrid":
                results = engine.search_hybrid(
                    query_text=args.text,
                    embed_type=args.type,
                    limit=args.limit
                )
            else:
                results = engine.search_similar(
                    query_text=args.text,
                    embed_type=args.type,
                    limit=args.limit
                )
            print(json.dumps({"status": "ok", "mode": args.mode, "results": results}, indent=2))

        elif args.command == "stats":
            engine.init_schema()
            stats = engine.get_stats()
            print(json.dumps({"status": "ok", **stats}, indent=2))

    finally:
        engine.close()


if __name__ == "__main__":
    main()
