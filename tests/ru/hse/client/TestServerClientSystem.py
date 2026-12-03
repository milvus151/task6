import os
import shutil
import socket
import time
from pathlib import Path
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired
from uuid import uuid4

import pytest

from ru.hse.client.Client import Client


def _wait_for_server(process, log_path: Path, server_url: str) -> None:
    deadline = time.monotonic() + 15
    ready_message = f"Server is running on {server_url}"
    while time.monotonic() < deadline:
        if process.poll() is not None:
            break
        if ready_message in log_path.read_text(encoding="utf-8", errors="replace"):
            return
        time.sleep(0.1)
    log = log_path.read_text(encoding="utf-8", errors="replace")
    raise RuntimeError(f"Java server did not become ready at {server_url}\n{log}")


class TestServerClientSystem:
    @pytest.fixture(scope="module")
    def server_for_tests(self, tmp_path_factory):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield server_url
            return

        project_root = Path(__file__).resolve().parents[4]
        jar_path = project_root / "server" / "HomeTask04Java.jar"
        java = shutil.which("java")
        if java is None:
            pytest.fail("Java is required for the system tests")
        server_dir = tmp_path_factory.mktemp("java-server")
        log_path = server_dir / "server.log"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        server_url = f"http://localhost:{port}"
        with log_path.open("w", encoding="utf-8") as log, Popen(
            [java, "-jar", str(jar_path), str(port)],
            cwd=server_dir,
            stdin=PIPE,
            stdout=log,
            stderr=STDOUT,
            text=True,
        ) as process:
            try:
                _wait_for_server(process, log_path, server_url)
                yield server_url
            finally:
                if process.poll() is None:
                    try:
                        process.communicate("stop\n", timeout=5)
                    except TimeoutExpired:
                        process.kill()
                        process.wait()

    @pytest.fixture(autouse=True)
    def setup_client(self, server_for_tests):
        self.client = Client(server_for_tests, None)

    def test_client_register_success(self):
        # arrange
        login = f"register_{uuid4().hex[:16]}"

        # act
        account = self.client.register(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None
        assert self.client.logout(account)

    def test_client_login_success(self):
        # arrange
        login = f"login_{uuid4().hex[:16]}"
        account = self.client.register(login, "somePassword")
        self.client.logout(account)

        # act
        account = self.client.login(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session is not None
        assert self.client.logout(account)
