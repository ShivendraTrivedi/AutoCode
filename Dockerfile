# AutoCode on Render: Python + g++ for compiling reference/brute C++ solutions
FROM python:3.11-slim

# Install g++ so executor can compile reference and brute C++ solutions
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code (config, package, frontend)
COPY config.yaml .
COPY autocode/ autocode/
COPY frontend/ frontend/

# Render sets PORT; default 8000 for local Docker
ENV PORT=8000
EXPOSE $PORT

# Run from project root so autocode package and config.yaml are found
CMD ["sh", "-c", "uvicorn autocode.app:app --host 0.0.0.0 --port $PORT"]
