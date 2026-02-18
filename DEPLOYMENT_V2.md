# Deployment Guide - YouTube RAG Assistant

Complete guide for deploying YouTube RAG Assistant to production.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Local Development](#local-development)
3. [Docker Deployment](#docker-deployment)
4. [Cloud Deployment](#cloud-deployment)
5. [Configuration](#configuration)
6. [Monitoring](#monitoring)
7. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Services

1. **Telegram Bot**
   - Create bot via [@BotFather](https://t.me/BotFather)
   - Get bot token: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`

2. **OpenAI Account**
   - Sign up at [platform.openai.com](https://platform.openai.com/)
   - Create API key: `sk-proj-...`
   - Add payment method

3. **Pinecone Account**
   - Sign up at [pinecone.io](https://www.pinecone.io/)
   - Create free serverless index:
     - Name: `youtube-rag`
     - Dimensions: `1536`
     - Metric: `cosine`
   - Get API key

### Optional Services

4. **LangSmith** (monitoring)
   - Sign up at [smith.langchain.com](https://smith.langchain.com/)
   - Create API key
   - Create project: `youtube-rag-assistant`

---

## Local Development

### Quick Start

```bash
# 1. Clone repository
git clone https://github.com/yourusername/youtube-rag-assistant.git
cd youtube-rag-assistant

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env with your API keys

# 5. Run bot
python main_optimized.py
```

### Development Mode

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install

# Run tests
pytest

# Run with hot reload (for development)
DEBUG=true python main_optimized.py
```

---

## Docker Deployment

### Using Docker Compose (Recommended)

```bash
# 1. Create .env file
cp .env.example .env
# Edit .env with your API keys

# 2. Build and start
docker-compose -f docker-compose.production.yml up -d

# 3. View logs
docker-compose logs -f youtube-rag-bot

# 4. Stop
docker-compose down
```

### Using Docker CLI

```bash
# 1. Build image
docker build -f Dockerfile.production -t youtube-rag-bot:latest .

# 2. Run container
docker run -d \
  --name youtube-rag-bot \
  --env-file .env \
  --restart unless-stopped \
  -v $(pwd)/logs:/app/logs \
  youtube-rag-bot:latest

# 3. View logs
docker logs -f youtube-rag-bot

# 4. Stop
docker stop youtube-rag-bot
docker rm youtube-rag-bot
```

---

## Cloud Deployment

### AWS EC2

#### 1. Launch EC2 Instance

```bash
# Amazon Linux 2 or Ubuntu 22.04
# Instance type: t3.small or larger
# Security group: Allow outbound HTTPS (443)
```

#### 2. Connect and Setup

```bash
# SSH into instance
ssh -i key.pem ec2-user@your-instance-ip

# Install Docker
sudo yum update -y
sudo yum install docker -y
sudo service docker start
sudo usermod -a -G docker ec2-user

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.24.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Clone repository
git clone https://github.com/yourusername/youtube-rag-assistant.git
cd youtube-rag-assistant

# Configure
cp .env.example .env
nano .env  # Add your API keys

# Deploy
docker-compose -f docker-compose.production.yml up -d
```

#### 3. Enable Auto-Start

```bash
# Create systemd service
sudo nano /etc/systemd/system/youtube-rag-bot.service
```

```ini
[Unit]
Description=YouTube RAG Assistant Bot
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/home/ec2-user/youtube-rag-assistant
ExecStart=/usr/local/bin/docker-compose -f docker-compose.production.yml up -d
ExecStop=/usr/local/bin/docker-compose -f docker-compose.production.yml down
User=ec2-user

[Install]
WantedBy=multi-user.target
```

```bash
# Enable service
sudo systemctl daemon-reload
sudo systemctl enable youtube-rag-bot
sudo systemctl start youtube-rag-bot

# Check status
sudo systemctl status youtube-rag-bot
```

### Google Cloud Run

```bash
# 1. Build and push image
gcloud builds submit --tag gcr.io/PROJECT_ID/youtube-rag-bot

# 2. Deploy
gcloud run deploy youtube-rag-bot \
  --image gcr.io/PROJECT_ID/youtube-rag-bot \
  --platform managed \
  --region us-central1 \
  --set-env-vars TELEGRAM_BOT_TOKEN=xxx,OPENAI_API_KEY=xxx,PINECONE_API_KEY=xxx \
  --memory 1Gi \
  --cpu 1 \
  --min-instances 1 \
  --max-instances 3
```

### DigitalOcean App Platform

```yaml
# app.yaml
name: youtube-rag-assistant
region: nyc
services:
  - name: bot
    github:
      repo: yourusername/youtube-rag-assistant
      branch: main
      deploy_on_push: true
    dockerfile_path: Dockerfile.production
    instance_count: 1
    instance_size_slug: basic-xxs
    envs:
      - key: TELEGRAM_BOT_TOKEN
        value: ${TELEGRAM_BOT_TOKEN}
        type: SECRET
      - key: OPENAI_API_KEY
        value: ${OPENAI_API_KEY}
        type: SECRET
      - key: PINECONE_API_KEY
        value: ${PINECONE_API_KEY}
        type: SECRET
```

```bash
# Deploy
doctl apps create --spec app.yaml
```

### Kubernetes (Advanced)

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: youtube-rag-bot
spec:
  replicas: 2
  selector:
    matchLabels:
      app: youtube-rag-bot
  template:
    metadata:
      labels:
        app: youtube-rag-bot
    spec:
      containers:
      - name: bot
        image: youtube-rag-bot:latest
        envFrom:
        - secretRef:
            name: bot-secrets
        resources:
          limits:
            memory: "1Gi"
            cpu: "1000m"
          requests:
            memory: "256Mi"
            cpu: "250m"
---
apiVersion: v1
kind: Secret
metadata:
  name: bot-secrets
type: Opaque
stringData:
  TELEGRAM_BOT_TOKEN: your_token
  OPENAI_API_KEY: your_key
  PINECONE_API_KEY: your_key
```

```bash
# Deploy
kubectl apply -f k8s/deployment.yaml

# Check status
kubectl get pods
kubectl logs -f deployment/youtube-rag-bot
```

---

## Configuration

### Environment Variables

#### Required

```env
# Telegram
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz

# OpenAI
OPENAI_API_KEY=sk-proj-...

# Pinecone
PINECONE_API_KEY=your-pinecone-api-key
PINECONE_INDEX_NAME=youtube-rag
```

#### Optional

```env
# Environment
ENVIRONMENT=production  # development, production, testing
DEBUG=false

# OpenAI Models
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
OPENAI_CHAT_MODEL=gpt-4o-mini
OPENAI_TEMPERATURE=0.0

# RAG Configuration
RAG_CHUNK_SIZE=1000
RAG_CHUNK_OVERLAP=200
RAG_SIMILARITY_TOP_K=4

# Rate Limiting
RATE_LIMIT_PER_USER=10  # requests per minute
RATE_LIMIT_WINDOW=60    # seconds

# Logging
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR, CRITICAL

# LangSmith (optional)
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your-langsmith-key
LANGCHAIN_PROJECT=youtube-rag-assistant
```

### Configuration Validation

Bot validates configuration on startup:

```python
try:
    app = BotApplication()
except ConfigurationError as e:
    print(f"Configuration error: {e}")
    sys.exit(1)
```

---

## Monitoring

### Logs

#### Local Logs

```bash
# View logs
tail -f logs/youtube_rag.log

# View errors only
tail -f logs/errors.log

# Search logs
grep "ERROR" logs/youtube_rag.log
```

#### Docker Logs

```bash
# Follow logs
docker logs -f youtube-rag-bot

# Last 100 lines
docker logs --tail 100 youtube-rag-bot

# Since timestamp
docker logs --since 2024-01-01T00:00:00 youtube-rag-bot
```

### Health Checks

```bash
# Check if container is running
docker ps | grep youtube-rag-bot

# Check bot health
docker exec youtube-rag-bot python -c "from rag_engine_optimized import YouTubeBrain; print('OK')"
```

### LangSmith Dashboard

1. Go to [smith.langchain.com](https://smith.langchain.com/)
2. Select your project: `youtube-rag-assistant`
3. View:
   - Request traces
   - Latency metrics
   - Token usage
   - Error rates

### Metrics Endpoint

```python
# Get stats via Telegram
/stats

# Response:
📊 Статистика
Обработано видео: 42
Всего векторов: 1,234
Индекс: youtube-rag
```

---

## Troubleshooting

### Bot Not Starting

**Symptom**: Container exits immediately

**Solutions**:

```bash
# Check logs
docker logs youtube-rag-bot

# Common issues:
# 1. Invalid API keys
#    → Verify .env file
# 2. Network issues
#    → Check firewall, proxy
# 3. Missing dependencies
#    → Rebuild image: docker build --no-cache ...
```

### Slow Video Processing

**Symptom**: Video takes >2 minutes to process

**Solutions**:

1. **Check video length**
   ```python
   # Adjust chunk size for long videos
   RAG_CHUNK_SIZE=1500
   RAG_CHUNK_OVERLAP=300
   ```

2. **Check Pinecone performance**
   ```bash
   # Verify index is in correct region
   # Upgrade to paid plan for better performance
   ```

3. **Check OpenAI rate limits**
   ```bash
   # Reduce concurrent requests
   # Upgrade API tier
   ```

### High Memory Usage

**Symptom**: Container using >1GB RAM

**Solutions**:

```bash
# Limit memory
docker run --memory="512m" ...

# Or in docker-compose.yml
services:
  bot:
    deploy:
      resources:
        limits:
          memory: 512M
```

### Rate Limit Errors

**Symptom**: "Rate limit exceeded" errors

**Solutions**:

```env
# Increase window
RATE_LIMIT_PER_USER=5
RATE_LIMIT_WINDOW=60
```

### Connection Errors

**Symptom**: "Connection timeout" errors

**Solutions**:

```bash
# Check network connectivity
curl https://api.openai.com
curl https://api.pinecone.io

# Check proxy settings
export HTTP_PROXY=http://proxy:port
export HTTPS_PROXY=http://proxy:port
```

---

## Updates & Maintenance

### Updating Bot

```bash
# Pull latest code
git pull origin main

# Rebuild image
docker-compose build

# Restart with new image
docker-compose down
docker-compose up -d

# Verify
docker-compose logs -f
```

### Database Backup

```python
# Pinecone automatically backs up data
# To export vectors:
from pinecone import Pinecone

pc = Pinecone(api_key="your-key")
index = pc.Index("youtube-rag")

# Fetch all vectors from namespace
vectors = index.fetch(ids=["id1", "id2", ...], namespace="video_id")
```

### Monitoring Costs

```bash
# OpenAI usage
# → Check https://platform.openai.com/usage

# Pinecone usage
# → Check https://app.pinecone.io/

# Estimate monthly cost:
# - OpenAI embeddings: $0.02 / 1M tokens
# - OpenAI GPT-4o-mini: $0.15 / 1M input tokens
# - Pinecone serverless: ~$5-20 / month
```

---

## Security Best Practices

1. **Never commit .env files**
   ```bash
   # Add to .gitignore
   echo ".env" >> .gitignore
   ```

2. **Use secrets management**
   ```bash
   # AWS Secrets Manager
   # Google Secret Manager
   # HashiCorp Vault
   ```

3. **Restrict API access**
   ```bash
   # Pinecone: Restrict by IP
   # OpenAI: Set spending limits
   ```

4. **Regular updates**
   ```bash
   # Update dependencies monthly
   pip install --upgrade -r requirements.txt
   
   # Check for security issues
   pip-audit
   ```

5. **Monitor logs for suspicious activity**
   ```bash
   # Alert on:
   # - Unusual request patterns
   # - Failed authentication
   # - High error rates
   ```

---

## Support

- 📧 Email: support@example.com
- 💬 Telegram: [@YouTubeRAGBot](https://t.me/YouTubeRAGBot)
- 🐛 Issues: [GitHub Issues](https://github.com/yourusername/youtube-rag-assistant/issues)
- 📖 Docs: [Wiki](https://github.com/yourusername/youtube-rag-assistant/wiki)

---

**Last Updated**: 2026-02-17
