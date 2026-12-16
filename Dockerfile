# StudySphere public demo image (works on Hugging Face Spaces "Docker" and on Render).
# Runs as one process: Flask app + on-disk Chroma index + small CPU embedding model.
# The demo data is re-seeded on every start, so a restart always gives a clean demo.
FROM python:3.10-slim

RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DEFAULT_TIMEOUT=120 \
    PORT=7860 \
    DEMO_MODE=1 \
    CHROMA_MODE=embedded \
    CHROMA_DB_PATH=./chroma_db \
    DOCUMENTS_DIR=./documents \
    EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
WORKDIR /home/user/app

# CPU-only PyTorch keeps the image far smaller than the default CUDA build.
RUN pip install --user torch==2.5.1+cpu --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple
COPY --chown=user requirements.txt .
RUN pip install --user -r requirements.txt

# Download the embedding model at build time so the first start is fast.
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-small-en-v1.5')"

COPY --chown=user . .

EXPOSE 7860
CMD python seed_demo.py && uvicorn app:asgi_app --host 0.0.0.0 --port ${PORT}
