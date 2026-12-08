from __future__ import annotations

import io
import tarfile
import time
from dataclasses import dataclass


EXECUTION_MARKER = "__RUNARENA_PROGRAM_STARTED__"
OUTPUT_LIMIT = 24_000


@dataclass
class ExecutionResult:
    exit_code: int | None
    stdout: str
    stderr: str
    timed_out: bool
    runtime_ms: int
    memory_exceeded: bool = False
    compiled: bool = True


class DockerSandbox:
    """Runs one test case in a fresh, constrained container.

    The worker is the only service with access to the Docker daemon. Source and input
    are copied into a fresh bounded tmpfs; the sandbox receives no network or secrets.
    """

    def __init__(self, image: str, client=None):
        self.log_config = None
        if client is None:
            import docker
            client = docker.from_env(timeout=10)
            self.log_config = docker.types.LogConfig(
                type="json-file", config={"max-size": "1m", "max-file": "1"}
            )
        self.client = client
        self.image = image

    @staticmethod
    def _command(language: str, time_limit_ms: int) -> list[str]:
        seconds = max(0.1, time_limit_ms / 1000)
        deadline = f"{seconds:.3f}s"
        if language == "python":
            program = f"timeout --signal=TERM --kill-after=0.2s {deadline} python3 -I -B /workspace/main.py < /workspace/input.txt"
        elif language == "cpp":
            program = (
                "g++ -std=c++20 -O2 -pipe -Wno-unused-result /workspace/main.cpp -o /tmp/main "
                f"&& printf '{EXECUTION_MARKER}\\n' "
                f"&& timeout --signal=TERM --kill-after=0.2s {deadline} /tmp/main < /workspace/input.txt"
            )
            return ["/bin/sh", "-c", program]
        elif language == "java":
            program = (
                "javac -encoding UTF-8 -d /tmp /workspace/Main.java "
                f"&& printf '{EXECUTION_MARKER}\\n' "
                f"&& timeout --signal=TERM --kill-after=0.2s {deadline} java -Xms16m -Xmx96m -Xss512k -cp /tmp Main < /workspace/input.txt"
            )
            return ["/bin/sh", "-c", program]
        else:
            raise ValueError("Unsupported language")
        return ["/bin/sh", "-c", f"printf '{EXECUTION_MARKER}\\n' && {program}"]

    def execute(self, language: str, source_code: str, input_text: str, time_limit_ms: int, memory_limit_mb: int) -> ExecutionResult:
        filename = {"python": "main.py", "cpp": "main.cpp", "java": "Main.java"}[language]
        archive = io.BytesIO()
        with tarfile.open(fileobj=archive, mode="w") as tar:
            for entry_name, content in ((filename, source_code), ("input.txt", input_text)):
                data = content.encode("utf-8")
                info = tarfile.TarInfo(name=entry_name)
                info.size = len(data)
                info.mode = 0o444
                info.uid = 10001
                info.gid = 10001
                tar.addfile(info, io.BytesIO(data))
        command = self._command(language, time_limit_ms)
        compile_grace = 9.0 if language in {"cpp", "java"} else 1.0
        hard_deadline = time.monotonic() + (time_limit_ms / 1000) + compile_grace + 1.0
        container = None
        started = time.monotonic()
        try:
            container = self.client.containers.create(
                image=self.image,
                command=command,
                working_dir="/workspace",
                network_mode="none",
                read_only=True,
                tmpfs={
                    "/workspace": "rw,noexec,nosuid,nodev,size=16m",
                    "/tmp": "rw,exec,nosuid,nodev,size=128m",
                },
                mem_limit=f"{memory_limit_mb}m",
                memswap_limit=f"{memory_limit_mb}m",
                nano_cpus=1_000_000_000,
                pids_limit=64,
                cap_drop=["ALL"],
                security_opt=["no-new-privileges=true"],
                user="10001:10001",
                environment={
                    "HOME": "/tmp",
                    "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                    "LANG": "C.UTF-8",
                    "JAVA_TOOL_OPTIONS": "-XX:ActiveProcessorCount=1 -XX:+UseSerialGC",
                },
                init=True,
                hostname="sandbox",
                labels={"runarena.managed": "true"},
                log_config=self.log_config,
            )
            container.put_archive("/workspace", archive.getvalue())
            container.start()
            timed_out = False
            while time.monotonic() < hard_deadline:
                container.reload()
                state = container.attrs.get("State", {})
                if not state.get("Running", False):
                    break
                time.sleep(0.05)
            else:
                timed_out = True
                try:
                    container.kill()
                except Exception:
                    pass

            container.reload()
            state = container.attrs.get("State", {})
            exit_code = state.get("ExitCode")
            oom = bool(state.get("OOMKilled", False))
            out = container.logs(stdout=True, stderr=False)
            err = container.logs(stdout=False, stderr=True)
            stdout = out.decode("utf-8", errors="replace")[:OUTPUT_LIMIT]
            stderr = err.decode("utf-8", errors="replace")[:OUTPUT_LIMIT]

            if language in {"cpp", "java"}:
                if EXECUTION_MARKER not in stdout:
                    return ExecutionResult(exit_code, stdout[-OUTPUT_LIMIT:], stderr[-OUTPUT_LIMIT:], False, int((time.monotonic() - started) * 1000), oom, False)
                stdout = stdout.split(EXECUTION_MARKER, 1)[1].lstrip("\r\n")
            else:
                if EXECUTION_MARKER not in stdout:
                    stdout = ""
                else:
                    stdout = stdout.split(EXECUTION_MARKER, 1)[1].lstrip("\r\n")

            return ExecutionResult(
                exit_code=exit_code,
                stdout=stdout[:OUTPUT_LIMIT],
                stderr=stderr[:OUTPUT_LIMIT],
                timed_out=timed_out or exit_code == 124,
                runtime_ms=int((time.monotonic() - started) * 1000),
                memory_exceeded=oom,
            )
        finally:
            if container is not None:
                try:
                    container.remove(force=True)
                except Exception:
                    pass


def normalize_output(value: str) -> str:
    return " ".join(value.split())


def evaluate_submission(source_code: str, language: str, tests: list[dict], time_limit_ms: int, memory_limit_mb: int, runner) -> dict:
    passed = 0
    total_runtime = 0
    last_output = ""
    last_error = ""
    verdict = "Accepted"

    for index, test in enumerate(tests, start=1):
        result: ExecutionResult = runner.execute(
            language=language,
            source_code=source_code,
            input_text=test["input"],
            time_limit_ms=time_limit_ms,
            memory_limit_mb=memory_limit_mb,
        )
        total_runtime += result.runtime_ms
        last_output = result.stdout[:OUTPUT_LIMIT]
        last_error = result.stderr[:OUTPUT_LIMIT]

        if result.memory_exceeded:
            verdict = "Memory Limit Exceeded"
            break
        if result.timed_out:
            verdict = "Time Limit Exceeded"
            break
        if result.exit_code != 0:
            if not result.compiled or (language == "python" and "SyntaxError" in result.stderr):
                verdict = "Compilation Error"
            else:
                verdict = "Runtime Error"
            break
        if normalize_output(result.stdout) != normalize_output(test["expected_output"]):
            verdict = "Wrong Answer"
            break
        passed += 1

    return {
        "verdict": verdict,
        "passed_count": passed,
        "total_count": len(tests),
        "runtime_ms": total_runtime,
        "output": last_output[:OUTPUT_LIMIT],
        "error": last_error[:OUTPUT_LIMIT],
    }
