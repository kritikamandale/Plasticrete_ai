FROM python:3.12-slim-bookworm

WORKDIR /app
ENV PIP_NO_CACHE_DIR=1 PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
# Use CPU PyTorch and the scikit-learn version stored in the model artifacts.
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0+cpu \
    && pip install -r requirements.txt scikit-learn==1.8.0

COPY . .
ARG RAILWAY_GIT_COMMIT_SHA
RUN python scripts/prepare_model_files.py \
    && python -c "from modules.m1_prediction.utils.preprocessor import Preprocessor; Preprocessor.load('models/m1/preprocessor')"

CMD ["sh", "-c", "exec uvicorn deployment.api.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
