# Architecture

RunArena uses a deliberately small service layout so the project is easy to run and understand.

```mermaid
flowchart LR
    Browser[React workspace] -->|HTTP /api| Proxy[Nginx]
    Proxy --> API[FastAPI API]
    API --> DB[(SQLite volume)]
    API -->|queued submission| DB
    Worker[Judge worker] -->|claims queued jobs| DB
    Worker -->|Docker Engine API| Sandbox[Fresh sandbox container]
    Sandbox -->|verdict data| Worker
    Worker --> DB
```

## Request lifecycle

1. A user creates an account or signs in. The API returns a short-lived signed bearer token.
2. The browser loads the public challenge catalog. Only statement, sample I/O, and limits are returned; hidden test cases remain server-side.
3. A submission is validated and saved with `queued` status. The API returns immediately rather than waiting for compilation or execution.
4. The worker atomically claims one queued row using a SQLite `BEGIN IMMEDIATE` transaction.
5. Each test case is run in a fresh sandbox container. The source and input are copied into a bounded per-container tmpfs; output is captured with a size cap.
6. The worker writes the verdict and timing to SQLite. The browser polls the owner's submission endpoint until the verdict is final.

## Services

- **frontend**: Vite-built React single-page application, served by Nginx.
- **api**: FastAPI auth, challenge catalog, submission and history endpoints.
- **worker**: separate process that claims and judges jobs.
- **sandbox-image**: language image with Python 3.12, GNU C++20 toolchain, and OpenJDK 17.
- **SQLite volume**: persistent state shared only by API and worker.

## Data model

- `users`: case-insensitive unique username and salted scrypt password hash.
- `problems`: public statement fields and private JSON test-case definition.
- `submissions`: owner, source, language, queue state, verdict, counts and timings.

The API checks submission ownership before returning an individual submission. The public problem routes never serialize the `tests_json` column.
