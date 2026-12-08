# Validation notes

The project was checked in the authoring environment before packaging.

## Checks completed

- Backend tests: **12 passed**. Coverage includes password hashing, auth/API flows, hidden-test secrecy, per-user submission access, queue claiming, judge verdict classification, and sandbox configuration/archive transfer.
- Python syntax compilation: all backend application and test modules passed `py_compile`.
- Frontend syntax: React JSX, JavaScript API client, Vite configuration, and entrypoint parsed successfully with the installed TypeScript parser.
- Starter solutions: all 72 bundled test executions passed locally (24 test cases across five problems, in Python, C++20, and Java 17).
- Configuration: Docker Compose and GitHub Actions YAML parsed successfully.

## Checks not run in this environment

- The full Vite production build was not run because package-registry access was unavailable during packaging.
- Docker image builds and real Python/C++/Java executions were not run because a Docker daemon was not available in the authoring environment. The sandbox behavior is covered by mocked Docker-client tests, but those are not a substitute for an end-to-end test on your machine.

The GitHub Actions workflow runs the backend tests and frontend production build when dependencies can be installed. Before public deployment, run the full Docker Compose flow and read the security notes in [`SECURITY.md`](SECURITY.md).
