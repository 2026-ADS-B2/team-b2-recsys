#!/usr/bin/env bash
# Build the Hugging Face Space folder (build/space) from the repo
set -e
cd "$(dirname "$0")/.."

rm -rf build/space
mkdir -p build/space
rsync -a \
  --exclude /.git --exclude /.venv --exclude /venv \
  --exclude /data --exclude /db --exclude /build \
  --exclude /mlruns --exclude /mlartifacts --exclude /mlflow.db \
  --exclude /.dvc --exclude /.env --exclude /.streamlit/secrets.toml \
  --exclude __pycache__ --exclude .pytest_cache --exclude .ruff_cache --exclude .DS_Store \
  ./ build/space/
cp deploy/Dockerfile build/space/Dockerfile
cp deploy/space_README.md build/space/README.md
echo "Ready: build/space"