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
# Hugging Face stores binary files with LFS: keep these rules in the Space
cat > build/space/.gitattributes <<'EOF'
*.parquet filter=lfs diff=lfs merge=lfs -text
*.png filter=lfs diff=lfs merge=lfs -text
*.jpg filter=lfs diff=lfs merge=lfs -text
*.jpeg filter=lfs diff=lfs merge=lfs -text
*.gif filter=lfs diff=lfs merge=lfs -text
*.ico filter=lfs diff=lfs merge=lfs -text
*.pdf filter=lfs diff=lfs merge=lfs -text
*.pkl filter=lfs diff=lfs merge=lfs -text
*.db filter=lfs diff=lfs merge=lfs -text
EOF
echo "Ready: build/space"