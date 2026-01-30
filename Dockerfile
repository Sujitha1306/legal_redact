# Use an official Python runtime
FROM python:3.9-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV DEBIAN_FRONTEND=noninteractive

# 1. Install System Dependencies
# Added 'libzbar0' for QR codes and build tools for python packages
RUN apt-get update && apt-get install -y \
    curl \
    gnupg \
    build-essential \
    libgl1 \
    libglib2.0-0 \
    libnss3 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libgtk-3-0 \
    libgbm1 \
    libasound2 \
    libzbar0 \
    && curl -fsSL https://deb.nodesource.com/setup_18.x | bash - \
    && apt-get install -y nodejs \
    && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

# 2. Install Python Dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 3. Download AI Models (CRITICAL STEP)
# Download Spacy model
RUN python -m spacy download en_core_web_md
# Pre-cache EasyOCR model (English) to avoid runtime download
RUN python -c "import easyocr; easyocr.Reader(['en'], gpu=False)"

# 4. Install Node Dependencies
WORKDIR /app/mcp/client
COPY mcp/client/package*.json ./
RUN npm install

# 5. Copy Application Code
WORKDIR /app
COPY . .

# Setup Entrypoint
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

# Expose Port
EXPOSE 8080

# Volumes
VOLUME ["/app/redacted_storage"]

ENTRYPOINT ["/app/entrypoint.sh"]