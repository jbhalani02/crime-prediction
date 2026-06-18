# Backend image for the AI Crime Intelligence System.
# Python 3.12 is used (not 3.14) for the widest ML-wheel compatibility.
FROM python:3.12-slim

# Build tools needed by some scientific packages (e.g. prophet/cmdstan).
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential gcc g++ \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install the CPU-only PyTorch first (the default wheel bundles CUDA and is huge).
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

# Install the rest of the dependencies (torch is already satisfied above).
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code.
COPY . .

ENV PYTHONUNBUFFERED=1
# Hugging Face Spaces routes traffic to port 7860 by default.
EXPOSE 7860

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
