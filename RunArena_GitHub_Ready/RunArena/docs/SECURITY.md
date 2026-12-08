# Security model and deployment notes

RunArena is a learning/demo implementation of an online judge. It includes meaningful isolation controls, but **Docker containers alone are not a complete security boundary for a public multi-tenant code execution service**. Do not expose this deployment to untrusted internet traffic or use it for sensitive workloads without a stronger execution architecture and independent security review.

## Included controls

- API and judge worker are separate services. The API never receives Docker socket access.
- The worker is the only component allowed to create sandbox containers, and the worker service itself has no network interface.
- Each test case runs in a new container with `network_mode=none`, read-only root filesystem, per-container bounded tmpfs for source/input, a non-root UID, dropped Linux capabilities, `no-new-privileges`, memory/swap limit, CPU quota, PID cap, bounded `/tmp`, and bounded Docker JSON logs.
- The runner image contains only the three supported language toolchains and core utilities.
- The API allows only a fixed language enum, limits source length, caps concurrent queued/running jobs per user, and rate-limits submissions per account.
- Hidden test cases are not exposed by public problem endpoints.
- Bearer tokens are signed and time-limited; passwords use per-account random salts with scrypt.
- Individual submissions are returned only to their owner.
- Nginx adds basic browser security headers and proxies only the API path.

## Important Docker socket boundary

The worker mounts `/var/run/docker.sock`. Access to the Docker daemon is effectively host-administrator access on a conventional Docker host. The socket is required by this demo's architecture and must never be available to submitted programs or to the API container. The worker image and code must be treated as trusted infrastructure. Do not run the worker on a machine that contains valuable secrets or unrelated workloads.

## Before any public deployment

1. Move the judge to dedicated, disposable worker VMs or an isolated host pool. Do not run public submissions on a developer laptop or general-purpose server.
2. Prefer a stronger sandbox runtime such as gVisor or Kata Containers, or a microVM design such as Firecracker. Enforce seccomp/AppArmor/SELinux profiles appropriate to that runtime.
3. Use a dedicated Docker daemon/VM for the worker, with no host mounts except the runtime socket and no credentials on the worker host.
4. Replace SQLite with a managed database and a durable queue for multi-worker deployments; add queue visibility timeouts, retries, dead-letter handling, and idempotency.
5. Add per-IP and per-account throttling at the reverse proxy, abuse detection, CAPTCHA/verification where appropriate, and global queue limits.
6. Apply egress controls outside the container as defense in depth. `network_mode=none` is still explicitly configured for every sandbox.
7. Add TLS, secret management, token revocation, password reset, audit logs, structured observability, backup/restore, and resource alarms.
8. Run dependency and container image scanning, pin production base images by digest, and rebuild regularly for security updates.
9. Review compiler/runtime flags and syscall needs for each language. Add only languages whose sandbox behavior has been tested.
10. Conduct independent threat modeling and penetration testing before accepting public user code.

## Operational notes

- The sandbox image is rebuilt when the Compose project is built. Rebuild after changing `sandbox/Dockerfile`.
- The worker uses CPU, memory and wall-clock caps but does not claim an exact per-process peak-memory measurement. The UI reports total judge wall time, which includes compilation time for compiled languages.
- Output is capped at the Docker logging layer and again in the worker. The sandbox filesystem is ephemeral and removed after each case.
- Never mount `.env`, database files, the Docker socket, host home directories, or production credentials into the sandbox.
