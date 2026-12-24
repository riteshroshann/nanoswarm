# the Rust sandbox: a compiler, and the Python that runs sandbox.py
FROM rust:1-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends python3-minimal libpython3-stdlib && rm -rf /var/lib/apt/lists/*
