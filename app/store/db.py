"""LangMem backed by a LangGraph BaseStore and tenant/customer-scoped namespaces.

InMemoryStore is for local development. Replace it with AsyncPostgresStore in production.
"""
from langgraph.store.postgres import PostgresStore
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row
from app.settings import settings

DATABASE_URL=settings.database_url

_pool = None
_checkpointer = None
_store = None

#embeddings = HuggingFaceEmbeddings(model_name=settings.embedding_model)

def get_connection_pool() -> ConnectionPool:
    """
    Lazily create a SINGLE ConnectionPool for the entire process.
    This is created once and reused everywhere.
    """
    global _pool
    if _pool is None:
        # 'autocommit=True' is often required for LangGraph operations
        _pool = ConnectionPool(conninfo=DATABASE_URL, kwargs={"autocommit": True, "row_factory": dict_row})
    return _pool


def get_checkpointer() -> PostgresSaver:
    """Lazily create the Checkpointer (saves conversation threads)."""
    global _checkpointer
    if _checkpointer is None:
        pool = get_connection_pool()
        _checkpointer = PostgresSaver(conn=pool)
        _checkpointer.setup()  # Auto-creates 'checkpoints' tables
    return _checkpointer


def get_store() -> PostgresStore:
    """Lazily create the Memory Store with Vector support."""
    global _store
    if _store is None:
        pool = get_connection_pool()
        # Configure pgvector for semantic search
        _store = PostgresStore(conn=pool)
        _store.setup() # Auto-creates 'store' tables and enables vector extension
    return _store


def close_pool():
    """Explicitly close the pool to prevent errors on shutdown."""
    global _pool
    if _pool is not None:
        print("Closing connection pool...")
        _pool.close()
