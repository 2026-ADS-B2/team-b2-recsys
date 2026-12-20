#!/bin/sh
# One container: the API stays internal, the movie app listens on $PORT
uvicorn api.main:app --host 127.0.0.1 --port 8000 &
exec streamlit run app/movie_app.py \
  --server.port "${PORT:-7860}" \
  --server.address 0.0.0.0 \
  --server.headless true \
  --server.fileWatcherType none