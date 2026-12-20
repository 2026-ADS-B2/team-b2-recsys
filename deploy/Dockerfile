# Deploy image for the Hugging Face Space: the API and the movie app in one container
FROM python:3.12-slim

# Hugging Face runs the container as user 1000
RUN useradd -m -u 1000 user

ENV HOME=/home/user \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    GIT_PYTHON_REFRESH=quiet \
    PORT=7860 \
    MLFLOW_TRACKING_URI=sqlite:////app/mlstore/mlflow.db \
    RECSYS_API_URL=http://127.0.0.1:8000 \
    RECSYS_DB_PATH=/app/db/recsys.db

WORKDIR /app
RUN chown user:user /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=user . .
# Snapshot of the processed MovieLens data (DVC is the source of truth)
COPY --chown=user deploy/data/processed/ data/processed/

USER user
# Train the kNN model and register it as @champion while building the image
RUN mkdir -p mlstore db \
 && python src/models/train_knn.py \
 && python src/models/register.py reports/knn_run.json

EXPOSE 7860
CMD ["sh", "deploy/start.sh"]