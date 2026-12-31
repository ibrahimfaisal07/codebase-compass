# Codebase Compass: Architecture

Goal: **$0 to build and use.** Everything runs on your own machine by default.

## 1. Big picture

```mermaid
flowchart LR
    U[Browser / curl] --> API[FastAPI]
    API --> ING[Ingestion + Tree-sitter]
    ING --> EMB[Embedder on CPU]
    EMB --> DB[(Postgres + pgvector)]
    API --> RET[Hybrid retrieval]
    RET --> DB
    RET --> LLM[Ollama on Windows]
    LLM --> VAL[Validate citations]
    VAL --> U
```

FastAPI and Postgres run in Docker Compose. Ollama runs directly on Windows so it can try to use your AMD GPU. The API reaches it at `http://host.docker.internal:11434`.

## 2. What to build each thing in

| Part | Use | Notes |
|---|---|---|
| Language | Python 3.12 | |
| API | FastAPI, Uvicorn, Pydantic | `pydantic-settings` for config |
| Database | `pgvector/pgvector:pg17` image | One database for vectors and keywords |
| DB access | SQLAlchemy 2, psycopg 3, Alembic | Alembic handles schema changes |
| ZIP handling | stdlib `zipfile` | Write your own path and size checks |
| Ignore rules | `pathspec` | |
| Parsing | `tree-sitter` plus the Python, JavaScript, TypeScript and Markdown grammar packages | |
| Embeddings | `sentence-transformers` with `BAAI/bge-small-en-v1.5` | Free, small, CPU-friendly, 384 dimensions |
| LLM | Ollama with `qwen3.5:9b` | Try `qwen3.5:4b` if too slow |
| LLM client | `httpx` | Keep it behind your own interface |
| UI | FastAPI's `/docs` page | Later: one plain HTML file, no framework |
| Tests | `pytest` | Fake embedder and fake LLM |
| Lint and types | `ruff`, `mypy` | |
| CI | GitHub Actions | A public repo keeps standard runners free |

## 3. Folder layout

```text
codebase-compass/
  app/
    main.py
    config.py
    api/            repositories.py, ask.py, health.py
    db/             models.py, session.py
    ingestion/      archive.py, filters.py, pipeline.py
    parsing/        treesitter.py, markdown.py, fallback.py
    embeddings/     base.py, local.py, fake.py
    retrieval/      semantic.py, keyword.py, fusion.py
    ai/             base.py, ollama.py, fake.py, prompt.py, validate.py
  alembic/
  eval/             questions.yaml, run.py, sample_repo/
  tests/            unit/, integration/
  Dockerfile
  docker-compose.yml
  .env.example
```

## 4. Data model

- `repositories`: id, name, status, file_count, created_at, embedding_model
- `source_files`: id, repository_id, file_path, language, content
- `code_chunks`: id, repository_id, source_file_id, chunk_type, symbol_name, content, start_line, end_line, `embedding vector(384)`, `search_vector tsvector`

Use `ON DELETE CASCADE` so deleting a repository removes its data. Changing embedding models means re-embedding, and a different vector size needs a migration.

## 5. Ingestion

1. Reject ZIPs over 50 MB. Count bytes while extracting; don't trust the sizes in the ZIP header.
2. Block `..`, absolute paths and symlinks. Never run uploaded code.
3. Skip ignored folders, binaries, `.env` files and key files.
4. Parse into functions, classes, methods and headings. Fall back to line windows.
5. Split long chunks. The embedding model reads at most 512 tokens and silently ignores the rest.
6. Embed in batches and save in one transaction.

Do this synchronously for the MVP.

## 6. Retrieval

- **Semantic:** top 20 by cosine distance, filtered by repository. Start with exact search (no vector index). It should be fast enough at this size and won't lose results to filtering.
- **Keyword:** Postgres full-text search with the `simple` configuration. Also index split identifiers, so `getUserById` matches "get user by id".
- **Fusion:** RRF, `score = sum(1 / (60 + rank))`. Keep the top 6.

## 7. Answering and refusal

- Give each retrieved chunk a short ID such as `C1`.
- Ask Ollama for JSON using its `format` schema option: `answerable`, `explanation`, `facts[{text, chunk_ids}]`, `inferences[]`.
- **The model only returns chunk IDs.** Your code looks up file paths and line numbers, so they can't be invented.
- Refuse if retrieval is weak, the model says `answerable: false`, or no valid ID is cited. Retry invalid JSON once, then refuse.
- Set `num_ctx` to at least 8192 so your context isn't cut off.
- Tune thresholds with your evaluation set.
- Treat repository text as data. A file could contain instructions aimed at the model.

A valid citation does not prove the chunk supports the claim. Check that by hand in your evaluation.

## 8. Keeping it free

| Item | Choice | Cost |
|---|---|---|
| App and database | Docker on your laptop | $0 (Docker Desktop is free for personal use and small businesses) |
| Embeddings and LLM | Local | $0 per request |
| CI | GitHub Actions, public repo | $0 |
| Hosting | None; users run it themselves | $0 |

**Optional hosted model:** Google's Gemini API has a free tier, but free-tier data may be used to improve Google's products. Use it only with public or fake code.

**Optional online demo:** Oracle Cloud Always Free currently lists 2 Arm cores and 12 GB of RAM. Expect a local LLM to be very slow there. It needs a card to sign up, and limits were halved in 2026, so don't depend on it. Add a password and disable public uploads first.

## 9. Build order

- [ ] **1. Foundation:** Compose, FastAPI, `/health`, first migration, CI
- [ ] **2. Ingestion:** safe ZIP extraction with tests, then parsing and line numbers
- [ ] **3. Retrieval:** embeddings, both searches, RRF
- [ ] **4. Answers:** Ollama, structured output, citation checks, refusal
- [ ] **5. Evaluation:** 15 to 20 questions, hit rate, refusal accuracy
- [ ] **6. Polish:** README, optional UI and demo

Finish and test retrieval before adding the LLM. If the right chunks aren't found, a better model won't fix it.