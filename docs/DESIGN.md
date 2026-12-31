# Codebase Compass
-----------
# Codebase Compass — Software Design Document

**Project:** Codebase Compass  
**Document:** Software Design Document  
**Status:** Initial Design / MVP  
**Primary Language:** Python  
**Backend Framework:** FastAPI  
**Database:** PostgreSQL + pgvector  
**Deployment Strategy:** Local-first, cloud-ready

---

# 1. Project Overview

## 1.1 Purpose

Codebase Compass is an AI-powered codebase knowledge assistant designed to help software developers understand unfamiliar codebases through natural-language questions.

Developers working with large or unfamiliar repositories often spend significant time navigating files, searching for implementations, and understanding how different parts of an application work. Documentation may be incomplete or outdated, and the developers who originally implemented certain features may no longer be available.

Codebase Compass aims to reduce this friction by allowing developers to upload a software repository and ask questions about its implementation.

The application processes the repository, extracts meaningful sections of source code and documentation, indexes those sections, and retrieves relevant information when a developer asks a question.

An AI language model then uses the retrieved information to generate an explanation supported by references to the original source files.

The primary design principle is:

**Answers must be grounded in retrieved source code, and the application must acknowledge when sufficient evidence is unavailable.**

## 1.2 Objectives

The MVP should:

- Allow developers to upload a repository as a ZIP archive.
- Extract and process supported source-code and documentation files.
- Divide source files into meaningful, searchable chunks.
- Generate vector embeddings for semantic retrieval.
- Support keyword-based and semantic search.
- Generate natural-language explanations using retrieved source code.
- Provide accurate file paths and line-number references.
- Refuse to answer questions when the available evidence is insufficient.
- Include automated tests and a small evaluation dataset.
- Run locally through Docker Compose.
- Support optional cloud deployment without requiring cloud infrastructure during development.

## 1.3 Target Users

The initial target users are:

- Software developers joining unfamiliar projects.
- Developers maintaining large or poorly documented repositories.
- Small software teams that need to make existing codebases easier to understand.
- Students learning how unfamiliar software projects are structured.

## 1.4 MVP Philosophy

The project will prioritize retrieval accuracy, source traceability, reproducibility, and reliability over feature quantity.

The initial release will focus on a limited number of programming languages and a single-repository workflow.

Features such as team management, billing, Git integrations, autonomous agents, and dependency-graph analysis are outside the initial scope.

---

# 2. Functional Requirements

## 2.1 Repository Ingestion

The application must allow a developer to upload a repository in ZIP format.

The ingestion pipeline should:

1. Accept a ZIP archive through the API.
2. Validate the archive and enforce upload limits.
3. Extract eligible files.
4. Ignore irrelevant directories and binary files.
5. Identify supported programming languages.
6. Parse source files into meaningful sections.
7. Record the original file path and line ranges for each section.
8. Generate embeddings for extracted chunks.
9. Store the chunks and associated metadata in PostgreSQL.

### Initial supported file types

| Language / Format | Extensions |
|---|---|
| Python | `.py` |
| JavaScript | `.js`, `.jsx`, `.mjs` |
| TypeScript | `.ts`, `.tsx` |
| Markdown | `.md` |

Additional languages may be supported in later versions.

### Files and directories to ignore

The ingestion pipeline should exclude common generated, dependency, and version-control directories, including:

- `node_modules/`
- `.git/`
- `__pycache__/`
- `.venv/`
- `venv/`
- `dist/`
- `build/`
- `coverage/`
- `.next/`

Binary files, oversized files, and unsupported formats should also be excluded.

The application should preserve the original source text rather than modifying or reformatting it during ingestion.

### Initial ingestion limits

To prevent excessively large uploads from overwhelming the application:

- Maximum ZIP archive size: 50 MB.
- Maximum eligible source files: 1,000.
- Maximum individual file size: configurable.
- Maximum extracted archive size: configurable.

These limits should be configurable rather than permanently hardcoded.

The MVP may process repositories synchronously within these limits. Background ingestion jobs can be introduced if processing time becomes a problem.

## 2.2 Code Chunking

Source files must be divided into meaningful sections before embedding generation.

Arbitrary fixed-size text splitting should not be the primary chunking strategy because it can divide functions or classes in the middle of their implementation.

The application should use Tree-sitter to parse supported programming languages.

Preferred chunk boundaries include:

- Functions.
- Classes.
- Methods.
- Module-level declarations.
- Documentation headings and sections.

Each chunk should retain:

- Repository identifier.
- Original file path.
- Programming language.
- Start line.
- End line.
- Original source text.
- Chunk type.
- Embedding vector.
- Relevant metadata.

Line numbers must be captured from the original file before any normalization or transformation.

If a file cannot be parsed successfully, the system may fall back to a simpler line-based chunking strategy rather than rejecting the entire repository.

## 2.3 Repository Search

The application must support natural-language searches across indexed repositories.

Examples:

- "Where is authentication handled?"
- "How does the application create a new project?"
- "Where is the database connection configured?"
- "Which function validates user input?"
- "Where are API errors handled?"

The retrieval system should combine two search approaches:

**Semantic search**

Uses vector embeddings and pgvector similarity search to retrieve conceptually relevant code sections.

**Keyword search**

Uses PostgreSQL full-text search to retrieve exact identifiers, function names, class names, and other important terms.

The two result sets should be combined using Reciprocal Rank Fusion (RRF).

This hybrid approach is intended to improve retrieval for both conceptual questions and exact code references.

## 2.4 AI-Generated Answers

After retrieving relevant code sections, the application should construct a context containing the retrieved source code and its metadata.

The AI model should receive:

- The developer's question.
- Relevant retrieved code sections.
- File paths.
- Original line ranges.
- Instructions to answer only using the provided evidence.

The model should return a structured response containing:

- A concise explanation.
- Explicit facts supported by the source code.
- Inferences, clearly distinguished from explicit facts.
- References to the retrieved source sections.
- An indication of whether sufficient evidence exists to answer.

The application must validate the generated response before returning it.

Citations must correspond to actual retrieved chunks. The language model must not be allowed to invent file paths or line numbers.

If the available context is insufficient, the application should return an appropriate refusal rather than generating an unsupported explanation.

## 2.5 Answer Refusal

The application should distinguish between answerable and unanswerable questions.

Examples of questions that should be refused include:

- Asking about functionality that does not exist in the repository.
- Asking about external services whose implementation is not present in the indexed files.
- Asking for information that cannot be established from the retrieved context.

Refusal decisions should not rely exclusively on a raw vector similarity score.

The initial implementation should use retrieval evidence, result quality, and calibrated thresholds evaluated against a small collection of answerable and unanswerable questions.

The system should be conservative when evidence is weak.

## 2.6 Evaluation

The project must include an automated evaluation suite.

The initial evaluation dataset should contain approximately 15–20 questions based on a known repository.

It should include:

- Questions with clearly identifiable answers.
- Questions requiring multiple source sections.
- Exact identifier searches.
- Conceptual questions.
- Questions with insufficient supporting evidence.

Evaluation should measure:

- Retrieval hit rate.
- Whether the expected source files appear in retrieved results.
- Citation accuracy.
- Correct refusal behaviour.
- Whether generated answers are supported by the retrieved evidence.

The evaluation dataset should be version-controlled and repeatable.

---

# 3. Non-Functional Requirements

## 3.1 Accuracy and Reliability

- Answers must be grounded in retrieved source code.
- Citations must reference valid source files and line ranges.
- Unsupported questions must be handled conservatively.
- A failure to parse one source file should not necessarily prevent ingestion of the remaining repository.
- Invalid model responses must be handled gracefully.

## 3.2 Performance

The MVP should prioritize reasonable performance on small and medium-sized repositories.

The application should:

- Avoid unnecessary embedding generation.
- Use database indexes for retrieval.
- Process files independently where practical.
- Limit the number of retrieved chunks passed to the language model.
- Avoid loading entire repositories into the model context.

Exact performance targets can be established after measuring the initial implementation.

## 3.3 Security

Repository source code may contain proprietary information and secrets.

The application should:

- Validate ZIP archives before extraction.
- Prevent ZIP path traversal attacks.
- Enforce upload and extraction limits.
- Avoid executing uploaded source code.
- Avoid logging full source-code contents.
- Keep API keys in environment variables.
- Never commit credentials to source control.
- Avoid sending repository content to external AI services unless explicitly configured.

For the initial portfolio version, repositories should be owned by the developer or contain synthetic data.

## 3.4 Maintainability

The backend should use a modular structure that separates ingestion, parsing, retrieval, AI generation, and API handling.

The AI provider and embedding provider should be configurable so that local and hosted implementations can be exchanged without rewriting the core application.

---

# 4. Technical Architecture

## 4.1 Backend

**Technology: Python + FastAPI**

FastAPI will provide the application's REST API.

Reasons for selection:

- Python has a strong ecosystem for AI and machine learning.
- FastAPI provides request validation through Pydantic.
- It supports asynchronous API operations.
- It automatically generates OpenAPI documentation.
- It integrates well with PostgreSQL and AI libraries.

The backend will be responsible for:

- Repository uploads.
- Archive validation and extraction.
- Source-code parsing.
- Chunk creation.
- Embedding generation.
- Database operations.
- Hybrid retrieval.
- AI prompt construction.
- Response validation.

## 4.2 Database

**Technology: PostgreSQL + pgvector**

PostgreSQL will act as the primary persistent data store.

The pgvector extension will provide vector storage and similarity search.

PostgreSQL full-text search will support keyword-based retrieval.

Using one database for both vector and keyword search avoids the additional operational complexity of maintaining a separate vector database.

### Initial database entities

**Repositories**

Stores information about uploaded repositories.

Potential fields:

- `id`
- `name`
- `created_at`
- `status`
- `file_count`

**Source Files**

Stores metadata and original source content.

Potential fields:

- `id`
- `repository_id`
- `file_path`
- `language`
- `content`

**Code Chunks**

Stores extracted sections of source files.

Potential fields:

- `id`
- `repository_id`
- `source_file_id`
- `chunk_type`
- `content`
- `start_line`
- `end_line`
- `embedding`
- `search_vector`

Database relationships should ensure that chunks remain associated with their original repository and source file.

## 4.3 Code Parsing

**Technology: Tree-sitter**

Tree-sitter will be used to identify meaningful syntactic structures in supported source files.

It will help identify functions, classes, methods, and other useful boundaries.

The parser should preserve the original line locations of extracted sections.

A fallback chunking mechanism will handle files that cannot be parsed successfully.

## 4.4 AI Provider Architecture

The application should support interchangeable AI providers.

Two separate capabilities are required:

**Embedding provider**

Converts source-code chunks and user questions into vector representations.

**Language model provider**

Generates natural-language answers using retrieved context.

The initial implementation should use provider abstractions to avoid coupling the application to one AI service.

### Local AI

Ollama may be used to run language models locally.

A local embedding model can be provided through a compatible sentence-transformer implementation.

Local inference avoids per-request API charges and prevents repository contents from needing to leave the developer's machine.

The development environment is a Windows laptop with 32 GB of RAM and an AMD GPU.

GPU acceleration will be treated as optional because compatibility depends on the specific GPU and inference runtime. CPU inference must remain supported.

### Hosted AI

An external AI API may be configured for users who prefer hosted inference or need better performance.

API credentials must be supplied through environment variables.

Hosted AI usage should be optional and should never be required to run the core application locally.

## 4.5 Retrieval-Augmented Generation

The application will use a Retrieval-Augmented Generation (RAG) pipeline.

The high-level process is:

1. Receive a developer question.
2. Generate an embedding for the question.
3. Perform vector similarity search.
4. Perform PostgreSQL keyword search.
5. Combine the result rankings using Reciprocal Rank Fusion.
6. Select the most relevant source chunks.
7. Construct a context containing the source text and metadata.
8. Submit the context and question to the configured language model.
9. Validate the model's structured response.
10. Verify that citations refer to retrieved chunks.
11. Return the explanation and source references.

The model should be explicitly instructed to distinguish between facts visible in the source and reasonable inferences.

The application must not treat semantic similarity as proof that a retrieved section answers a question.

---

# 5. System Components

The initial backend should be organized into the following logical components.

### API Layer

Handles HTTP requests, request validation, response formatting, and error handling.

### Ingestion Service

Validates uploaded archives, extracts eligible files, and coordinates repository processing.

### Parsing Service

Identifies source structures and creates code chunks with accurate line metadata.

### Embedding Service

Generates embeddings using the configured embedding provider.

### Retrieval Service

Executes semantic and keyword searches and combines their rankings.

### AI Service

Constructs prompts, invokes the configured language model, and validates structured responses.

### Evaluation Service

Runs the evaluation dataset and calculates retrieval and answer-quality metrics.

These components should remain separate so they can be tested independently.

---

# 6. API Design

The MVP will expose a REST API.

Initial proposed endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/repositories/upload` | Upload a repository ZIP |
| GET | `/repositories` | List indexed repositories |
| GET | `/repositories/{id}` | Retrieve repository information |
| GET | `/repositories/{id}/status` | Check ingestion status |
| DELETE | `/repositories/{id}` | Delete a repository and its indexed data |
| POST | `/repositories/{id}/ask` | Ask a question about a repository |
| GET | `/health` | Check API and database health |

The API should use Pydantic schemas to validate incoming requests and outgoing responses.

The question endpoint should return an explanation, supporting citations, and an indication of whether the response is sufficiently grounded.

---

# 7. Development and Deployment Architecture

## 7.1 Local Development

The application will be developed locally on Windows.

Docker Compose will provide a reproducible environment containing:

- FastAPI backend.
- PostgreSQL with the pgvector extension.

The application should be usable without deploying any cloud resources.

Local AI models will run separately through the configured inference runtime.

The database should use a persistent Docker volume so that repository data survives container restarts.

## 7.2 Containerization

The backend will have a Dockerfile.

Docker Compose will define the local services and their configuration.

The goal is to allow another developer to clone the project and start the backend and database using a small number of commands.

The AI inference runtime should not be required to run inside the backend container.

This keeps the API container lightweight and allows the model provider to run locally or remotely.

## 7.3 CI/CD

**Technology: GitHub Actions**

The CI pipeline should automatically run when changes are pushed or a pull request is opened.

Initial pipeline stages:

1. Install Python dependencies.
2. Run formatting and lint checks.
3. Run static type checks where configured.
4. Run unit tests.
5. Start a PostgreSQL/pgvector service.
6. Run database integration tests.
7. Run relevant retrieval and evaluation tests.

The pipeline should not require a paid hosted AI API.

Tests should use deterministic fixtures, mocked AI providers, or local-compatible test implementations.

## 7.4 Cloud Deployment

Cloud deployment is a later MVP milestone rather than a prerequisite for development.

The initial goal is to produce a working local application before introducing cloud costs.

Potential deployment options include:

- Azure Container Apps.
- AWS container hosting services.

The final provider should be selected based on current free allowances, student credits, persistent database costs, and actual resource requirements.

The application should be designed so that deployment does not require significant changes to its core code.

Cloud deployment must include cost monitoring and appropriate resource limits.

No continuously running GPU instance or expensive managed database should be required.

---

# 8. Cost Management Strategy

Keeping the project affordable is an explicit architectural requirement.

The application should be developed with a local-first approach.

### Development costs

| Component | Planned approach |
|---|---|
| Backend hosting | Run locally |
| PostgreSQL | Local Docker container |
| Vector database | pgvector |
| Embeddings | Local model |
| Language model | Ollama where practical |
| CI/CD | GitHub Actions free allowance |
| Containerization | Docker |
| Cloud infrastructure | Not required during development |

### AI costs

Local AI inference will be the default development option.

A hosted model API may be used optionally for demonstrations or comparisons.

The application should support configurable providers so that changing providers does not require changes to ingestion or retrieval logic.

Hosted model requests should be limited by controlling:

- Number of retrieved chunks.
- Maximum context size.
- Maximum response length.
- Number of requests.
- Embedding generation frequency.

### Cloud costs

Cloud deployment should be introduced only when the local implementation is stable.

The application should avoid resources that incur continuous charges when not being used.

Free-tier allowances and student credits should be treated as temporary benefits rather than permanent infrastructure guarantees.

---

# 9. Testing Strategy

Testing is a core part of the project rather than a final development task.

## 9.1 Unit Tests

Unit tests should cover:

- ZIP validation.
- Archive path traversal protection.
- File filtering.
- Language identification.
- Source-code parsing.
- Chunk boundaries.
- Original line-number preservation.
- Embedding input preparation.
- Prompt construction.
- Response validation.
- Citation verification.

## 9.2 Integration Tests

Integration tests should cover:

- PostgreSQL connectivity.
- Repository persistence.
- Chunk storage.
- Vector insertion and retrieval.
- Keyword search.
- Hybrid result ranking.
- Repository deletion.
- Retrieval and refusal behaviour.

## 9.3 Evaluation Dataset

A small manually curated dataset should be created using a known repository.

The dataset should contain questions, expected source files, relevant line ranges, and whether the question is answerable.

Evaluation should establish whether the retrieval system consistently returns the expected source sections.

The refusal mechanism should be tested against questions that cannot be answered using the indexed repository.

## 9.4 AI Testing

Tests should not depend on a specific live AI provider.

The AI provider interface should allow deterministic mock implementations to be used during automated testing.

This ensures that CI remains repeatable and does not incur unnecessary API costs.

---

# 10. MVP Scope

## Included in MVP

- ZIP repository upload.
- Archive validation and extraction.
- Python, JavaScript, TypeScript, and Markdown support.
- Tree-sitter-based source parsing.
- Meaningful code chunking.
- Exact source line metadata.
- Local embedding support.
- PostgreSQL and pgvector.
- Hybrid semantic and keyword retrieval.
- Configurable AI language model provider.
- Grounded natural-language explanations.
- Source citations.
- Conservative answer refusal.
- Automated unit and integration tests.
- Evaluation dataset.
- Docker Compose development environment.
- GitHub Actions CI pipeline.
- Optional cloud deployment.

## Deferred to Later Versions

- GitHub repository integration.
- Automatic synchronization and incremental updates.
- Multiple users and team management.
- Authentication and authorization beyond basic development safeguards.
- Billing and subscription management.
- Large-scale monorepo processing.
- Advanced dependency graphs and call-graph analysis.
- Change-impact analysis.
- Autonomous agents.
- Code modification or pull-request generation.
- Support for additional programming languages.
- Advanced web dashboard.

The MVP will not claim to understand dependency relationships or predict the impact of code changes. Those capabilities would require additional static analysis beyond semantic retrieval.

---

# 11. Proposed Development Milestones

## Milestone 1 — Project Foundation

- Create the FastAPI project structure.
- Configure PostgreSQL with pgvector.
- Create initial database schemas.
- Set up Docker Compose.
- Implement the health endpoint.
- Configure GitHub Actions.
- Add initial unit tests.

## Milestone 2 — Repository Ingestion

- Implement ZIP upload and validation.
- Implement safe archive extraction.
- Add file filtering.
- Integrate Tree-sitter.
- Implement code and documentation chunking.
- Preserve original source locations.
- Store source files and chunks in PostgreSQL.

## Milestone 3 — Embeddings and Retrieval

- Integrate a local embedding model.
- Generate and store chunk embeddings.
- Implement vector similarity search.
- Implement PostgreSQL full-text search.
- Combine search results using RRF.
- Test retrieval against known questions.

## Milestone 4 — AI Question Answering

- Implement the AI provider abstraction.
- Integrate a local language model.
- Add optional hosted API support.
- Construct context-aware prompts.
- Implement structured response validation.
- Verify source citations.
- Implement insufficient-evidence refusal behaviour.

## Milestone 5 — Evaluation and Reliability

- Create the evaluation dataset.
- Implement retrieval metrics.
- Test citation accuracy.
- Evaluate refusal behaviour.
- Add integration tests.
- Improve retrieval and refusal thresholds based on results.

## Milestone 6 — Deployment

- Finalize the Docker image.
- Document local setup.
- Evaluate low-cost cloud hosting options.
- Deploy the backend if the expected cost is acceptable.
- Document environment configuration.
- Verify the deployed application's functionality.

---

# 12. Success Criteria

The MVP will be considered successful when:

1. A developer can upload a supported repository ZIP.
2. The application extracts and indexes eligible source files.
3. Source sections retain accurate file paths and line numbers.
4. Developers can ask natural-language questions about the repository.
5. The retrieval system finds relevant code using both semantic and keyword search.
6. Generated explanations are grounded in retrieved source material.
7. Citations correspond to real source files and line ranges.
8. Unsupported questions are handled through an explicit refusal.
9. Automated tests validate the important ingestion, retrieval, and response behaviours.
10. Another developer can run the backend and database locally through Docker Compose.
11. The application can operate without requiring paid AI APIs or continuously running cloud infrastructure.

---

# 13. Final Design Principles

The following principles will guide implementation decisions throughout development:

**1. Evidence over confidence**

The system should prioritize source-backed explanations rather than convincing but unsupported answers.

**2. Simplicity over unnecessary infrastructure**

Use PostgreSQL for both vector and keyword retrieval rather than introducing multiple databases.

**3. Local-first development**

The application must be fully testable without paid cloud infrastructure.

**4. Provider independence**

Embedding and language model providers should be interchangeable.

**5. Reproducibility**

The development environment and test suite should be reproducible through Docker and automated CI.

**6. Measurable quality**

Retrieval accuracy, citation correctness, and refusal behaviour should be evaluated rather than assumed.

**7. Controlled scope**

The first release should solve repository understanding through evidence-backed search and explanations. More advanced code intelligence features should only be introduced when the underlying system is reliable.

---

**End of Document**