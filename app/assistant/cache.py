"""Cache de respostas: exato e semântico, sempre no escopo da empresa e da versão do índice."""

import hashlib
import re

from psycopg.types.json import Jsonb

from . import config, db, telemetry


def normalize(question: str) -> str:
    return re.sub(r"\s+", " ", question).strip().lower()


def index_version(tenant_id: str) -> int:
    with db.connect() as conn:
        row = conn.execute("SELECT version FROM tenant_index WHERE tenant_id = %s", (tenant_id,)).fetchone()
        if row:
            return int(row[0])
        conn.execute(
            "INSERT INTO tenant_index (tenant_id, version) VALUES (%s, 1) ON CONFLICT (tenant_id) DO NOTHING",
            (tenant_id,),
        )
        row = conn.execute("SELECT version FROM tenant_index WHERE tenant_id = %s", (tenant_id,)).fetchone()
    return int(row[0]) if row else 1


def exact_key(tenant_id: str, version: int, question: str) -> str:
    material = f"{tenant_id}\n{version}\n{normalize(question)}"
    return hashlib.sha256(material.encode()).hexdigest()


def get_exact(tenant_id: str, question: str) -> dict | None:
    version = index_version(tenant_id)
    with telemetry.tracer.start_as_current_span("cache.exact"):
        with db.connect() as conn:
            row = conn.execute(
                "SELECT response FROM answer_cache WHERE cache_key = %s AND tenant_id = %s AND index_version = %s",
                (exact_key(tenant_id, version, question), tenant_id, version),
            ).fetchone()
        return row[0] if row else None


def put_exact(tenant_id: str, question: str, response: dict, version: int) -> None:
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO answer_cache (cache_key, tenant_id, index_version, question, response) "
            "VALUES (%s, %s, %s, %s, %s) "
            "ON CONFLICT (cache_key) DO UPDATE SET response = EXCLUDED.response, created_at = NOW()",
            (exact_key(tenant_id, version, question), tenant_id, version, question, Jsonb(response)),
        )


def get_semantic(tenant_id: str, embedding: list[float]) -> tuple[dict, float] | None:
    version = index_version(tenant_id)
    with telemetry.tracer.start_as_current_span("cache.semantic"):
        with db.connect() as conn:
            row = conn.execute(
                "SELECT response, 1 - (embedding <=> %s::vector) AS similarity FROM semantic_cache "
                "WHERE tenant_id = %s AND index_version = %s "
                "ORDER BY embedding <=> %s::vector LIMIT 1",
                (db.vector_literal(embedding), tenant_id, version, db.vector_literal(embedding)),
            ).fetchone()
        if row and row[1] >= config.SEMANTIC_CACHE_THRESHOLD:
            return row[0], float(row[1])
        return None


def put_semantic(tenant_id: str, question: str, embedding: list[float], response: dict, version: int) -> None:
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO semantic_cache (tenant_id, index_version, question, embedding, response) "
            "VALUES (%s, %s, %s, %s::vector, %s)",
            (tenant_id, version, question, db.vector_literal(embedding), Jsonb(response)),
        )
