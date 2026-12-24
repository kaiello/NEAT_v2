"""Disposable standalone Neo4j Community for local synthetic runs only."""
from contextlib import contextmanager
import json
import logging
import os
import re
import secrets
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from urllib.parse import urlsplit
from uuid import uuid4

IMAGE = "docker.io/library/neo4j@sha256:b944bf395bc785d9f3f270a7f0dc3ff0b25c5f4268d01d63b727485fda5587d2"
DOCKER = ("docker", "--host", "unix:///var/run/docker.sock")


def engine() -> str:
    name = os.environ.get("NEAT_LOCAL_ENGINE", "podman")
    if name not in ("podman", "docker"):
        raise ValueError("unsupported local engine")
    return name


def _call(args, env):
    return subprocess.check_output(args, env=env, text=True, timeout=60,
                                   stdin=subprocess.DEVNULL, stderr=subprocess.PIPE).strip()


def pod(runtime, *args, auth=None):
    extra = {"NEO4J_AUTH": auth} if auth else {}
    if runtime == "docker":
        # Do not let a user profile or ambient context select a different daemon.
        with TemporaryDirectory() as home:
            env = dict(PATH="/usr/local/bin:/usr/bin:/bin", HOME=home, DOCKER_CONFIG=home)
            return _call((*DOCKER, *args), env | extra)
    if runtime != "podman" or os.getenv("CONTAINER_HOST"):
        raise ValueError("local Podman required")
    selected = os.getenv("CONTAINER_CONNECTION")
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("DOCKER_", "CONTAINER_", "CONTAINERS_", "NEO4J_"))}
    if sys.platform == "win32":
        # Recheck the local machine even when invoked outside the native gate.
        rows = json.loads(_call(("podman", "system", "connection", "list", "--format", "json"), env))
        active, = [row for row in rows if row["Default"] is True]
        uri = urlsplit(active["URI"])
        if (active["IsMachine"] is not True or uri.scheme != "ssh"
                or uri.hostname not in ("localhost", "127.0.0.1", "::1")
                or selected and active["Name"] != selected):
            raise ValueError("local Podman machine required")
        options = ("--connection", active["Name"])
    else:
        if selected:
            raise ValueError("unexpected Podman connection")
        options = ("--remote=false",)
    return _call(("podman", *options, *args), env | extra)


def cleanup(runtime: str, owner: str, name: str | None = None):
    """A child cleans just its nonce. The verifier sweeps its own run after a timeout."""
    if not re.fullmatch("[0-9a-f]{32}", owner):
        raise ValueError("invalid run ID")
    filters = ["--filter", "label=neat.run=" + owner]
    if name is not None:
        filters.extend(["--filter", "name=" + name])
    listing = ["ps", "--all", "--no-trunc", *filters, "--format", "{{.ID}} {{.Names}}"]
    ids = []
    for line in pod(runtime, *listing).splitlines():
        match = re.fullmatch(r"([0-9a-f]{64}) (neat-test-" + owner + r"-[0-9a-f]{32})", line)
        if not match or (name is not None and match[2] != name):
            raise RuntimeError("container ownership mismatch")
        ids.append(match[1])
    if ids:
        options = ("-t", "20") if runtime == "podman" else ("--volumes",)
        pod(runtime, "rm", "--force", *options, *ids)
        if pod(runtime, *listing):
            raise RuntimeError("test container still present")


@contextmanager
def sandbox():
    from neo4j import GraphDatabase
    from neo4j.exceptions import ServiceUnavailable
    from .graph import NeoGraph

    logging.getLogger("neo4j.notifications").setLevel(logging.WARNING)
    password = secrets.token_hex(24)
    runtime = engine()
    owner = os.environ.get("NEAT_RUN_ID", uuid4().hex)
    if not re.fullmatch("[0-9a-f]{32}", owner):
        raise ValueError("invalid run ID")
    name = "neat-test-" + owner + "-" + uuid4().hex
    try:
        cid = pod(runtime, "run", "-d", "--pull=never", "--rm", "--name", name,
                  "--label", "neat.run=" + owner,
                  "--publish", "127.0.0.1::7687", "-e", "NEO4J_AUTH",
                  "-e", "NEO4J_server_memory_heap_initial__size=256m",
                  "-e", "NEO4J_server_memory_heap_max__size=512m",
                  "-e", "NEO4J_server_memory_pagecache_size=128m",
                  "-e", "NEO4J_server_http_enabled=false",
                  "-e", "NEO4J_dbms_usage__report_enabled=false",
                  IMAGE, auth="neo4j/" + password)
        if not re.fullmatch("[0-9a-f]{64}", cid):
            raise RuntimeError("unexpected container ID")
        addresses = {line.strip() for line in pod(runtime, "port", cid, "7687/tcp").splitlines() if line.strip()}
        if len(addresses) != 1:
            raise RuntimeError("expected a single loopback port")
        address = addresses.pop()
        if not re.fullmatch(r"127\.0\.0\.1:[0-9]+", address):
            raise RuntimeError("loopback binding required")
        with GraphDatabase.driver("bolt://" + address, auth=("neo4j", password),
                                  connection_timeout=3, max_transaction_retry_time=8) as driver:
            for _ in range(60):
                time.sleep(1)
                try:
                    driver.verify_connectivity()
                    break
                except (OSError, ServiceUnavailable):
                    continue
            else:
                raise RuntimeError("Neo4j startup failed")
            yield NeoGraph(driver)
    finally:
        cleanup(runtime, owner, name)
