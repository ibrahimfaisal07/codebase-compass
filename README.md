# Codebase Compass
-----------
## Docker Run
```
open docker desktop then:

# --- NO NEED--
# Build the image and name it "codebase-compass"
docker build -t codebase-compass .

# Run a container from that image, passing your .env and mapping port 8000
docker run --rm --env-file .env -p 8000:8000 codebase-compass
# -----

# Compose the whole thing
docker compose up

# Compose automatically builds the image the first time; later, use docker compose up --build whenever you change Dockerfile or pyproject.toml, and docker compose down to stop and clean up.
```

## Description
Ai Powered knowledge assistant for software repos. Client wants developers to give the application a codebase then ask questions about it in plain english. Client wants the application to understnd the repo well enough to retrieve relevant sections of code and explain what they do, and he wants it to show exactly where it finds its information.

## Workflow
1. Add a repo
> A developer uploads a zip of their project and provies a repository source
2. The application processes it
> It reads the source files and docs, identifies meaningful code sections and makes them searchable
3. Ask a question
> The developer asks a question
4. Get an evidence based answer
> The app explains its answer, with links to the actual source files and line ranges

| Requirement | What I'd expect |
|--------|--------|
| Repository upload | I can upload a repository and process it |
| Code understanding | Code is divided into meaningful searchable sections |
| Search | Relevant sections are retrieved for questions |
| Answers | AI explanations are grounded in retrieved source |
| Citations | File paths and line ranges are accurate |
| Refusal | Unsupported questions receive an honest response |
| Testing | Automated tests cover important behaviour |
| Reproducibility | Another developer can run it locally using Docker |
| Deployment | I can access a working hosted version |


