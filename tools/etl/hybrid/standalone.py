"""R11. Disposable Linux alternative to the local Podman sandbox."""
from contextlib import contextmanager
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import tarfile
from tempfile import TemporaryDirectory
import time

from neat.graph import NeoGraph

ARCHIVE_SHA = "63a686fc7cd28cbbfeb7cb5a98c6d47569914546f23a571390a9d1a1a65bd286"


def _install(root):
    data = Path(os.environ["NEAT_NEO4J_ARCHIVE"]).read_bytes()
    if sha256(data).hexdigest() != ARCHIVE_SHA:
        raise ValueError("expected Neo4j Community 5.26.12 Unix archive")
    with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
        archive.extractall(root, filter="data")
    return Path(root, "neo4j-community-5.26.12")


def _configure(home, port, password, env):
    config = home / "conf/neo4j.conf"
    defaults = config.read_text().replace("server.http.enabled=true", "server.http.enabled=false")
    config.write_text(defaults + f"""
dbms.security.auth_enabled=true
dbms.usage_report.enabled=false
server.default_listen_address=127.0.0.1
server.bolt.listen_address=127.0.0.1:{port}
server.memory.heap.initial_size=256m
server.memory.heap.max_size=512m
server.memory.pagecache.size=128m
""")
    # Pass a private argument file so the launcher command contains no password.
    args = home / "initial"
    args.write_text(password)
    subprocess.run([home / "bin/neo4j-admin", "dbms", "set-initial-password", "@" + str(args)],
                   cwd=home, env=env, check=True, timeout=60,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    args.unlink()


@contextmanager
def sandbox():
    with TemporaryDirectory() as root:
        home = _install(root)
        from neo4j import GraphDatabase

        password = secrets.token_hex(24)
        env = dict(PATH=os.environ["PATH"], HOME=root)
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
            _configure(home, port, password, env)
        log = home / "console"
        with log.open("wb") as output, subprocess.Popen(
                [home / "bin/neo4j", "console"], cwd=home, env=env, start_new_session=True,
                stdout=output, stderr=subprocess.STDOUT) as server:
            try:
                for _ in range(120):
                    if server.poll() is not None:
                        raise RuntimeError("Neo4j startup failed")
                    info = log.read_text()
                    if "Started." in info and any(f"Bolt enabled on {host}:{port}." in info
                                                 for host in ("localhost", "127.0.0.1")):
                        break
                    time.sleep(0.5)
                else:
                    raise RuntimeError("Neo4j startup timed out")
                with GraphDatabase.driver(f"bolt://127.0.0.1:{port}", auth=("neo4j", password),
                                          telemetry_disabled=True, connection_timeout=3) as driver:
                    driver.verify_connectivity()
                    yield NeoGraph(driver)
            finally:
                if server.poll() is None:
                    server.terminate()
                    try:
                        server.wait(timeout=30)
                    except subprocess.TimeoutExpired:
                        os.killpg(server.pid, signal.SIGKILL)
