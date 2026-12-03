FROM python:3.10-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install system dependencies including ffmpeg for Whisper and libpq for Postgres
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install python requirements
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy model artifacts into container
COPY rf_model.pkl /app/rf_model.pkl
COPY random_forest_model.pkl* /app/
COPY feature_order.pkl /app/feature_order.pkl
COPY text_model.pkl /app/text_model.pkl
COPY mobilenetv2_phishing.pth /app/mobilenetv2_phishing.pth

# Copy backend application
COPY backend/app /app/backend/app

# Set python path so "app..." modules resolve cleanly
ENV PYTHONPATH=/app/backend
WORKDIR /app/backend

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
