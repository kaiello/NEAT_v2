"""Disposable standalone Neo4j Community for local synthetic runs only."""
from contextlib import contextmanager
import logging
import os
import re
import secrets
import subprocess
import time
from uuid import uuid4

from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable
from .graph import NeoGraph

IMAGE = "docker.io/library/neo4j@sha256:b944bf395bc785d9f3f270a7f0dc3ff0b25c5f4268d01d63b727485fda5587d2"


def engine() -> str:
    name = os.environ.get("NEAT_LOCAL_ENGINE", "podman")
    if name not in ("podman", "docker"):
        raise ValueError("unsupported local engine")
    return name


def pod(*args, env=None):
    return subprocess.check_output(args, text=True, env=env).strip()


@contextmanager
def sandbox():
    logging.getLogger("neo4j.notifications").setLevel(logging.WARNING)
    password = secrets.token_hex(24)
    runtime = engine()
    cid = pod(runtime, "run", "-d", "--pull=never", "--rm", "--name", "neat-test-" + uuid4().hex,
              "--publish", "127.0.0.1::7687", "-e", "NEO4J_AUTH",
              "-e", "NEO4J_server_memory_heap_initial__size=256m",
              "-e", "NEO4J_server_memory_heap_max__size=512m",
              "-e", "NEO4J_server_memory_pagecache_size=128m",
              "-e", "NEO4J_server_http_enabled=false",
              IMAGE, env=dict(os.environ, NEO4J_AUTH="neo4j/" + password))
    if not re.fullmatch("[0-9a-f]{64}", cid):
        raise RuntimeError("unexpected container ID")
    try:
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
        options = ["--ignore", "-t", "20"] if runtime == "podman" else ["--volumes"]
        subprocess.run([runtime, "rm", "--force", *options, cid],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=runtime == "docker")
