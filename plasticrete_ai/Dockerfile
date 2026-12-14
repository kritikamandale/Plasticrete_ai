FROM python:3.12-slim-bookworm

RUN useradd --create-home --uid 1000 appuser && mkdir /app && chown appuser:appuser /app
WORKDIR /app
ENV PIP_NO_CACHE_DIR=1 PYTHONUNBUFFERED=1
ENV PLASTICRETE_COMPACT_MODELS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1

RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
# Use CPU PyTorch and the scikit-learn version stored in the model artifacts.
RUN pip install --index-url https://download.pytorch.org/whl/cpu torch==2.6.0+cpu \
    && pip install -r requirements.txt scikit-learn==1.8.0

ENV HOME=/home/appuser
COPY --chown=appuser:appuser . .
USER appuser
ARG RAILWAY_GIT_COMMIT_SHA
RUN python scripts/prepare_model_files.py \
    && python -m scripts.export_inference_models models m1 \
    && python -m scripts.export_inference_models models m4 \
    && python -m scripts.check_prediction

EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn deployment.api.app:app --host 0.0.0.0 --port ${PORT:-8000}"]
