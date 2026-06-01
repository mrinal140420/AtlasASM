FROM python:3.11-slim

RUN apt-get update && apt-get install -y \
    nmap \
    wget \
    unzip \
    && rm -rf /var/lib/apt/lists/*

# Install subfinder v2.14.0
RUN wget -q https://github.com/projectdiscovery/subfinder/releases/download/v2.14.0/subfinder_2.14.0_linux_amd64.zip \
    && unzip -o subfinder_2.14.0_linux_amd64.zip \
    && mv subfinder /usr/local/bin/ \
    && rm subfinder_2.14.0_linux_amd64.zip

# Install ProjectDiscovery httpx (renamed to pd-httpx to avoid collision with Python httpx)
RUN wget -q https://github.com/projectdiscovery/httpx/releases/download/v1.6.8/httpx_1.6.8_linux_amd64.zip \
    && unzip -o httpx_1.6.8_linux_amd64.zip \
    && mv httpx /usr/local/bin/pd-httpx \
    && rm httpx_1.6.8_linux_amd64.zip

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
