FROM python:3.11-slim

# Prevent Python from writing .pyc files and using buffered stdout
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set working directory
WORKDIR /app

# Install system dependencies (optional: needed if you use Pillow or similar)
# RUN apt-get update && apt-get install -y --no-install-recommends \
#     libjpeg62-turbo-dev zlib1g-dev && \
#     rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the necessary code
COPY app.py .
COPY static ./static

# .env is NOT copied (good!), it will be provided at runtime by docker-compose

# Default command
CMD ["python", "app.py"]
