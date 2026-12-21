"""Connections for private graph clients. Imports are lazy in the ingest image."""
from contextlib import contextmanager
import json
import os
import re


@contextmanager
def remote_graph():
    import boto3
    from neo4j import GraphDatabase
    from .graph import NeoGraph

    uri = os.environ["NEAT_GRAPH_URI"]
    if not re.fullmatch(r"(neo4j|bolt)\+s://[a-zA-Z0-9.-]+(?::[0-9]+)?", uri):
        raise ValueError("private TLS graph endpoint required")
    data = boto3.client("secretsmanager").get_secret_value(SecretId=os.environ["NEAT_GRAPH_SECRET"])
    secret = json.loads(data["SecretString"])
    auth = (secret["username"], secret["password"])
    with GraphDatabase.driver(uri, auth=auth, connection_timeout=5,
                              max_transaction_retry_time=5) as driver:
        yield NeoGraph(driver)


def local_graph():
    from .local import sandbox
    return sandbox()
