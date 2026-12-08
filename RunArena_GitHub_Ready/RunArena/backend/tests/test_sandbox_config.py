import io
import tarfile

from app.judge import DockerSandbox, EXECUTION_MARKER


class FakeContainer:
    def __init__(self):
        self.attrs = {"State": {"Running": False, "ExitCode": 0, "OOMKilled": False}}
        self.archive = None
        self.started = False
        self.removed = False

    def put_archive(self, path, data):
        assert path == "/workspace"
        self.archive = data
        return True

    def start(self):
        self.started = True

    def reload(self):
        return None

    def logs(self, stdout=True, stderr=True):
        if stdout and not stderr:
            return (EXECUTION_MARKER + "\nhello\n").encode()
        if stderr and not stdout:
            return b""
        return (EXECUTION_MARKER + "\nhello\n").encode()

    def remove(self, force=False):
        self.removed = True


class FakeContainers:
    def __init__(self):
        self.last_kwargs = None
        self.container = FakeContainer()

    def create(self, **kwargs):
        self.last_kwargs = kwargs
        return self.container


class FakeDockerClient:
    def __init__(self):
        self.containers = FakeContainers()


def test_sandbox_uses_no_host_mount_and_applies_container_limits():
    client = FakeDockerClient()
    runner = DockerSandbox("runarena-sandbox:test", client=client)
    result = runner.execute("python", "print('hello')", "", 1000, 128)

    args = client.containers.last_kwargs
    assert args["network_mode"] == "none"
    assert args["read_only"] is True
    assert args["cap_drop"] == ["ALL"]
    assert args["security_opt"] == ["no-new-privileges=true"]
    assert args["pids_limit"] == 64
    assert args["mem_limit"] == "128m"
    assert "volumes" not in args
    assert client.containers.container.started is True
    assert client.containers.container.removed is True
    assert result.stdout == "hello\n"

    with tarfile.open(fileobj=io.BytesIO(client.containers.container.archive), mode="r") as archive:
        assert set(archive.getnames()) == {"main.py", "input.txt"}
        source = archive.extractfile("main.py").read().decode()
    assert source == "print('hello')"
