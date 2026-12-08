# RunArena

**Code. Run. Rise.** — a polished online coding practice platform with an asynchronous judge, account-based submission history, and disposable execution containers.

![RunArena](docs/runarena-preview.svg)

RunArena lets a learner choose a problem, write a solution in Python 3.12, C++20, or Java 17, submit it, and receive an instant-style verdict from a separate judge worker. Five sample problems are seeded automatically.

## Features

- **Problem workspace:** searchable challenge list, difficulty filters, statements, constraints, tags, sample input/output, and time/memory limits.
- **Code editor:** language switcher, starter templates, line numbers, tab indentation, reset, and `Ctrl + Enter` submission shortcut.
- **Online judge:** asynchronous submission queue, hidden test cases, accepted/wrong answer/runtime error/compile error/time limit/memory limit verdicts, pass counts, captured output, and judge timing.
- **Accounts:** registration, sign-in, salted password hashing, signed expiring bearer tokens, and user-specific submission history.
- **Execution isolation:** fresh container for every test case, no network, read-only root filesystem, bounded source/input tmpfs, non-root UID, dropped capabilities, memory/CPU/PID limits, no-new-privileges, and capped logs.
- **Developer experience:** Docker Compose, backend unit/integration tests, CI workflow, architecture notes, and security deployment guidance.

## Quick start (recommended)

### Requirements

- Docker Desktop with Linux containers enabled (Windows/macOS) or Docker Engine + Docker Compose plugin (Linux)
- At least 4 GB free RAM recommended for the first build (the sandbox image includes a C++ compiler and Java JDK)
- Ports `8080` and `8000` available

### 1. Get the project

```bash
git clone https://github.com/YOUR_USERNAME/RunArena.git
cd RunArena
```

Or download the project ZIP and extract it. To publish this folder to your own GitHub repository, create an empty repository on GitHub, then run these commands from the extracted `RunArena` directory:

```bash
git init
git branch -M main
git add .
git commit -m "Initial RunArena release"
git remote add origin https://github.com/YOUR_USERNAME/RunArena.git
git push -u origin main
```

### 2. Configure the secret

```bash
cp .env.example .env
```

Generate a strong key and paste it into `.env` as `SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Keep `.env` private. It is excluded by `.gitignore`.

### 3. Build and start

```bash
docker compose up --build -d
```

The first build downloads and installs the language runtimes. It may take several minutes depending on your connection.

### 4. Open RunArena

- **Application:** http://localhost:8080
- **API health:** http://localhost:8000/api/health
- **Interactive API docs:** http://localhost:8000/docs

Create an account from the application, open a challenge, choose a language, and submit a solution. The judge worker updates the verdict automatically.

### 5. Inspect logs / stop

```bash
docker compose logs -f --tail=150
# stop services; keep database volume
docker compose down
```

To remove the database volume as well (destructive):

```bash
docker compose down -v
```

## Supported languages and submission contract

| Language | Runtime / compiler | Required source file | Entry point |
|---|---|---|---|
| Python | Python 3.12 | `main.py` | top-level script |
| C++ | GNU C++20 | `main.cpp` | `int main()` |
| Java | OpenJDK 17 | `Main.java` | `public class Main` with `public static void main(String[] args)` |

Solutions use standard input and standard output. Each test case starts a new sandbox, supplies the problem input through stdin, and compares whitespace-normalized output. Do not print explanatory text around the required answer.

### Included challenges

1. Two Sum — Easy / Arrays
2. Maximum Subarray — Medium / Dynamic Programming
3. Palindrome Number — Easy / Math
4. Greatest Common Divisor — Easy / Math
5. FizzBuzz — Easy / Implementation

Problem statements and sample cases are public. Hidden judge cases are kept in backend-side definitions/database and are never returned by public problem endpoints.

## Local development without Docker Compose

The recommended path is Docker Compose because the judge needs a Docker daemon. For frontend-only work, you can run Vite separately:

```bash
cd frontend
npm install
npm run dev
```

The API and sandbox worker still need to be started with Docker Compose. To run backend tests locally:

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest -q
```

The backend tests use a temporary SQLite database and a fake execution runner; they do not require Docker. Actual code submissions do require a functioning Docker daemon and the `runarena-sandbox:1.0` image.

## Project structure

```text
RunArena/
├── backend/
│   ├── app/
│   │   ├── auth.py          # password hashing and bearer-token auth
│   │   ├── config.py        # environment configuration
│   │   ├── database.py      # SQLite schema and seed data
│   │   ├── judge.py         # constrained Docker execution and verdict logic
│   │   ├── main.py          # FastAPI routes
│   │   └── worker.py        # queue consumer / judge worker
│   ├── tests/               # auth, API, and verdict tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/                 # React UI, API client, styles
│   ├── Dockerfile
│   └── nginx.conf
├── sandbox/Dockerfile       # Python, C++ and Java execution image
├── docs/                    # architecture and security model
├── .github/workflows/ci.yml
├── docker-compose.yml
└── .env.example
```

## Configuration

| Variable | Default | Description |
|---|---|---|
| `SECRET_KEY` | local-development key | Signing key for access tokens. Replace before deployment. |
| `ENVIRONMENT` | `development` | Set to `production` to reject the built-in development secret. |
| `WEB_PORT` | `8080` | Host port for the frontend. |
| `API_PORT` | `8000` | Host port for FastAPI. |
| `TOKEN_MINUTES` | `720` | Access token lifetime. |
| `MAX_SOURCE_BYTES` | `50000` | Maximum submitted source size. |
| `MAX_ACTIVE_SUBMISSIONS` | `3` | Per-account queued/running submission cap. |
| `MAX_SUBMISSIONS_PER_MINUTE` | `12` | Per-account submission rate cap. |

## Tests and CI

```bash
cd backend && pytest -q
cd ../frontend && npm install && npm run build
```

GitHub Actions runs backend tests and the frontend production build on pushes and pull requests.

## Security — read before exposing the service

RunArena is designed as a portfolio/demo platform, not a production public judge. The judge worker requires access to the host Docker socket, which is effectively host-administrator access. Submitted code does **not** receive that socket, but a container runtime escape remains a host risk. Docker containers are not an absolute security boundary.

Before accepting untrusted public submissions, move judging to dedicated disposable worker hosts and use a stronger sandbox such as gVisor, Kata Containers, or microVMs, plus independent threat modeling and penetration testing. Read [`docs/SECURITY.md`](docs/SECURITY.md) for the full model and deployment checklist.

## License

MIT — see [`LICENSE`](LICENSE).
