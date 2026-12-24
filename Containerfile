# Linux amd64, CPython 3.12 on Debian bookworm. Build for one Lambda architecture.
FROM docker.io/library/python@sha256:782412e85d0f0984994c290652577d4018aff08145c85b262bb63dc0c7522254 AS dependencies

# The only writable working area needed at invocation time is /tmp.
ENV HOME=/tmp TMPDIR=/tmp XDG_CACHE_HOME=/tmp/.cache \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_THREAD_LIMIT=1
WORKDIR /var/task
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr=5.3.0-2 tesseract-ocr-eng=1:4.1.0-2 \
    && rm -rf /var/lib/apt/lists/* \
    && tesseract --list-langs | grep -qx eng
COPY requirements-ingest.txt ./
RUN python -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: -r requirements-ingest.txt \
    && python -m pip check

# Supply the pinned Linux wheels as an offline build mount at /opt/wheels.
FROM docker.io/library/python@sha256:782412e85d0f0984994c290652577d4018aff08145c85b262bb63dc0c7522254 AS search
ENV HOME=/tmp TMPDIR=/tmp XDG_CACHE_HOME=/tmp/.cache \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_THREAD_LIMIT=1 \
    NEAT_MODEL_DIR=/var/task/models
WORKDIR /var/task
COPY requirements-search.txt ./
RUN python -m pip install --no-index --find-links=/opt/wheels --no-cache-dir \
    --only-binary=:all: -r requirements-search.txt && python -m pip check
COPY neat/__init__.py neat/core.py neat/store.py neat/connection.py neat/graph.py \
     neat/plan.py neat/evidence.py \
     neat/discovery.py neat/facets.py neat/intent.py neat/nlp.py neat/rank.py neat/query.py neat/handlers.py ./neat/
# Only the two approved files enter this stage from --build-context models=out/models.
RUN install -d -m 0755 /var/task/models
COPY --from=models --chmod=0444 tokenizer.json model.onnx /var/task/models/
USER 65534:65534
RUN python -B -c "from pathlib import Path; from neat import rank; root = Path('/var/task/models'); rank._read(root / 'tokenizer.json'); rank._read(root / 'model.onnx')"
ENTRYPOINT ["/usr/local/bin/python", "-m", "awslambdaric"]
CMD ["neat.handlers.search"]

FROM dependencies AS ingest
COPY neat/__init__.py neat/core.py neat/store.py neat/extract.py neat/handlers.py neat/query.py \
     neat/plan.py neat/evidence.py \
     neat/connection.py neat/graph.py neat/discovery.py neat/facets.py neat/intent.py neat/nlp.py ./neat/
USER 65534:65534
ENTRYPOINT ["/usr/local/bin/python", "-m", "awslambdaric"]
CMD ["neat.handlers.ingest"]
