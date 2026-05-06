# Use a Python base image with build tools for ML libraries
FROM python:3.11-slim

# Set environment variables to prevent Python from writing pyc files and buffering stdout
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies for TensorFlow/Scikit-Learn
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create directories for data and models
RUN mkdir -p /app/data /app/models

# Copy the toolkit code
COPY . .

# Expose the internal port for the Nginx proxy
EXPOSE 8000

# Start the FastAPI gateway
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
