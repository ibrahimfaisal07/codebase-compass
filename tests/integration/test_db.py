from fastapi.testclient import TestClient
from sqlalchemy import inspect, select, text

from app.db.models import CodeChunk, Repository, SourceFile
from app.db.session import SessionLocal, engine
from app.main import app


def test_health_endpoint_with_real_db() -> None:
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"


def test_schema_and_pgvector_installed() -> None:
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    assert {"repositories", "source_files", "code_chunks"}.issubset(tables)

    with engine.connect() as conn:
        ext = conn.execute(
            text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
        ).scalar_one_or_none()
    assert ext == "vector"


def test_repository_cascade_delete() -> None:
    db = SessionLocal()
    repo_id = None
    try:
        repo = Repository(
            name="test-repo",
            status="ready",
            file_count=1,
            embedding_model="BAAI/bge-small-en-v1.5",
        )
        db.add(repo)
        db.flush()
        repo_id = repo.id

        source_file = SourceFile(
            repository_id=repo.id,
            file_path="app/example.py",
            language="python",
            content="def hello():\n    return 'world'\n",
        )
        db.add(source_file)
        db.flush()

        chunk = CodeChunk(
            repository_id=repo.id,
            source_file_id=source_file.id,
            chunk_type="function",
            symbol_name="hello",
            content="def hello():\n    return 'world'\n",
            start_line=1,
            end_line=2,
            embedding=[0.0] * 384,
        )
        db.add(chunk)
        db.commit()

        # Deleting the repository should cascade and delete its files and chunks.
        db.delete(repo)
        db.commit()

        remaining_files = db.scalars(
            select(SourceFile).where(SourceFile.repository_id == repo_id)
        ).all()
        remaining_chunks = db.scalars(
            select(CodeChunk).where(CodeChunk.repository_id == repo_id)
        ).all()
        assert remaining_files == []
        assert remaining_chunks == []
    finally:
        if repo_id is not None:
            leftover = db.get(Repository, repo_id)
            if leftover is not None:
                db.delete(leftover)
                db.commit()
        db.close()
