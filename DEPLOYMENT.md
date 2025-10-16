# Deployment Guide

Complete guide for deploying the Slackbot Content Pipeline to production environments.

## Table of Contents

- [Prerequisites](#prerequisites)
- [Pre-Deployment Checklist](#pre-deployment-checklist)
- [Local Docker Deployment](#local-docker-deployment)
- [Cloud Platform Deployments](#cloud-platform-deployments)
  - [AWS ECS/Fargate](#aws-ecsfargate)
  - [Google Cloud Run](#google-cloud-run)
  - [Azure Container Instances](#azure-container-instances)
  - [DigitalOcean App Platform](#digitalocean-app-platform)
  - [Railway](#railway)
  - [Render](#render)
- [Database Setup](#database-setup)
- [Monitoring and Logging](#monitoring-and-logging)
- [Security Best Practices](#security-best-practices)
- [Troubleshooting](#troubleshooting)

## Prerequisites

Before deploying, ensure you have:

- [ ] Docker installed (for local testing)
- [ ] Git repository access
- [ ] All required API keys and tokens
- [ ] Supabase project with database schema deployed
- [ ] Slack app configured with proper scopes and tokens
- [ ] Cloud platform account (AWS, GCP, Azure, etc.)

## Pre-Deployment Checklist

### 1. Environment Variables

Create a `.env` file from `.env.example` and fill in all required values:

```bash
cp .env.example .env
```

**Required Variables:**
```env
# Slack
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_APP_TOKEN=xapp-your-token

# Database
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-key

# AI Services
GROQ_API_KEY=your-key
TAVILY_API_KEY=your-key
```

**Optional but Recommended:**
```env
# Cache
UPSTASH_REDIS_REST_URL=https://your-redis.upstash.io
UPSTASH_REDIS_REST_TOKEN=your-token

# Notion
NOTION_SECRET_TOKEN=ntn_your-token
NOTION_DATABASE_ID=your-db-id
```

### 2. Database Setup

Run the SQL schema in your Supabase project:

1. Open Supabase SQL Editor
2. Execute `create_tables_simple.sql`
3. Verify tables created: `batches`, `keywords`, `clusters`, `outlines`
4. Ensure pgvector extension is enabled

### 3. Test Locally

Always test locally before deploying:

```bash
# Build image
docker build -t slackbot-content-pipeline:latest .

# Test run
docker-compose up

# Verify in Slack
/process
```

### 4. Review Configuration

Check `app/config.py` for any environment-specific settings:

```python
MAX_KEYWORDS_PER_BATCH = 1000
EMBEDDING_BATCH_SIZE = 32
MAX_CLUSTERS_TO_PROCESS = 10
```

## Local Docker Deployment

### Using Docker Compose (Recommended)

```bash
# 1. Clone repository
git clone <repository-url>
cd slackbot-content-pipeline

# 2. Configure environment
cp .env.example .env
# Edit .env with your values

# 3. Build and start
docker-compose up -d

# 4. View logs
docker-compose logs -f slackbot

# 5. Check health
docker ps  # Should show "healthy" status

# 6. Stop
docker-compose down
```

### Manual Docker Commands

```bash
# Build
docker build -t slackbot-content-pipeline:latest .

# Run
docker run -d \
  --name slackbot \
  --env-file .env \
  -v $(pwd)/reports:/app/reports \
  --restart unless-stopped \
  slackbot-content-pipeline:latest

# View logs
docker logs -f slackbot

# Stop
docker stop slackbot
docker rm slackbot
```

## Cloud Platform Deployments

### AWS ECS/Fargate

#### Prerequisites
- AWS CLI installed and configured
- ECR repository created
- ECS cluster created

#### Step 1: Push Image to ECR

```bash
# Authenticate Docker to ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  123456789012.dkr.ecr.us-east-1.amazonaws.com

# Build and tag
docker build -t slackbot-content-pipeline .
docker tag slackbot-content-pipeline:latest \
  123456789012.dkr.ecr.us-east-1.amazonaws.com/slackbot:latest

# Push
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/slackbot:latest
```

#### Step 2: Create Task Definition

Create `ecs-task-definition.json`:

```json
{
  "family": "slackbot-content-pipeline",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "2048",
  "memory": "4096",
  "executionRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
  "containerDefinitions": [
    {
      "name": "slackbot",
      "image": "123456789012.dkr.ecr.us-east-1.amazonaws.com/slackbot:latest",
      "essential": true,
      "environment": [
        {"name": "APP_ENV", "value": "production"}
      ],
      "secrets": [
        {
          "name": "SLACK_BOT_TOKEN",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789012:secret:slackbot/slack-bot-token"
        },
        {
          "name": "SUPABASE_URL",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789012:secret:slackbot/supabase-url"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/slackbot",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "healthCheck": {
        "command": ["CMD-SHELL", "python -c 'import sys; sys.exit(0)'"],
        "interval": 30,
        "timeout": 5,
        "retries": 3,
        "startPeriod": 60
      }
    }
  ]
}
```

#### Step 3: Store Secrets in AWS Secrets Manager

```bash
# Create secrets
aws secretsmanager create-secret \
  --name slackbot/slack-bot-token \
  --secret-string "xoxb-your-token"

aws secretsmanager create-secret \
  --name slackbot/supabase-url \
  --secret-string "https://your-project.supabase.co"

# Repeat for all secrets
```

#### Step 4: Create ECS Service

```bash
# Register task definition
aws ecs register-task-definition \
  --cli-input-json file://ecs-task-definition.json

# Create service
aws ecs create-service \
  --cluster slackbot-cluster \
  --service-name slackbot-service \
  --task-definition slackbot-content-pipeline \
  --desired-count 1 \
  --launch-type FARGATE \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-12345],securityGroups=[sg-12345],assignPublicIp=ENABLED}"
```

#### Step 5: Monitor

```bash
# Check service status
aws ecs describe-services \
  --cluster slackbot-cluster \
  --services slackbot-service

# View logs
aws logs tail /ecs/slackbot --follow
```

### Google Cloud Run

#### Prerequisites
- gcloud CLI installed
- Google Cloud project created
- Artifact Registry repository created

#### Step 1: Push Image to Artifact Registry

```bash
# Authenticate
gcloud auth configure-docker us-central1-docker.pkg.dev

# Build and push
docker build -t slackbot-content-pipeline .
docker tag slackbot-content-pipeline \
  us-central1-docker.pkg.dev/your-project/slackbot/slackbot:latest
docker push us-central1-docker.pkg.dev/your-project/slackbot/slackbot:latest
```

#### Step 2: Create Secret Manager Secrets

```bash
# Create secrets
echo -n "xoxb-your-token" | \
  gcloud secrets create slack-bot-token --data-file=-

echo -n "https://your-project.supabase.co" | \
  gcloud secrets create supabase-url --data-file=-

# Repeat for all secrets
```

#### Step 3: Deploy to Cloud Run

```bash
gcloud run deploy slackbot-content-pipeline \
  --image us-central1-docker.pkg.dev/your-project/slackbot/slackbot:latest \
  --platform managed \
  --region us-central1 \
  --memory 4Gi \
  --cpu 2 \
  --timeout 3600 \
  --no-allow-unauthenticated \
  --set-secrets SLACK_BOT_TOKEN=slack-bot-token:latest,SLACK_APP_TOKEN=slack-app-token:latest,SUPABASE_URL=supabase-url:latest,SUPABASE_KEY=supabase-key:latest,GROQ_API_KEY=groq-api-key:latest,TAVILY_API_KEY=tavily-api-key:latest \
  --min-instances 1 \
  --max-instances 1
```

**Note**: Cloud Run is designed for HTTP services. For a long-running bot like this, consider using **Google Compute Engine** or **GKE** instead.

#### Alternative: Google Compute Engine

```bash
# Create VM instance
gcloud compute instances create-with-container slackbot \
  --container-image us-central1-docker.pkg.dev/your-project/slackbot/slackbot:latest \
  --machine-type n1-standard-2 \
  --boot-disk-size 20GB \
  --zone us-central1-a \
  --container-restart-policy always \
  --container-env-file .env
```

#### Step 4: Monitor

```bash
# View logs
gcloud run logs read --service slackbot-content-pipeline --limit 50

# Or for Compute Engine
gcloud compute instances get-serial-port-output slackbot
```

### Azure Container Instances

#### Prerequisites
- Azure CLI installed
- Resource group created
- Container registry created

#### Step 1: Push Image to ACR

```bash
# Login to ACR
az acr login --name yourregistry

# Build and push
docker build -t slackbot-content-pipeline .
docker tag slackbot-content-pipeline yourregistry.azurecr.io/slackbot:latest
docker push yourregistry.azurecr.io/slackbot:latest
```

#### Step 2: Create Azure Key Vault and Store Secrets

```bash
# Create Key Vault
az keyvault create \
  --name slackbot-vault \
  --resource-group slackbot-rg \
  --location eastus

# Add secrets
az keyvault secret set \
  --vault-name slackbot-vault \
  --name slack-bot-token \
  --value "xoxb-your-token"

# Repeat for all secrets
```

#### Step 3: Deploy Container Instance

Create `azure-deployment.yaml`:

```yaml
apiVersion: '2021-09-01'
location: eastus
name: slackbot-container
properties:
  containers:
  - name: slackbot
    properties:
      image: yourregistry.azurecr.io/slackbot:latest
      resources:
        requests:
          cpu: 2
          memoryInGb: 4
      environmentVariables:
      - name: SLACK_BOT_TOKEN
        secureValue: xoxb-your-token
      - name: SLACK_APP_TOKEN
        secureValue: xapp-your-token
      - name: SUPABASE_URL
        secureValue: https://your-project.supabase.co
      - name: SUPABASE_KEY
        secureValue: your-key
      - name: GROQ_API_KEY
        secureValue: your-key
      - name: TAVILY_API_KEY
        secureValue: your-key
      - name: APP_ENV
        value: production
  osType: Linux
  restartPolicy: Always
  imageRegistryCredentials:
  - server: yourregistry.azurecr.io
    username: yourregistry
    password: your-registry-password
type: Microsoft.ContainerInstance/containerGroups
```

Deploy:

```bash
az container create \
  --resource-group slackbot-rg \
  --file azure-deployment.yaml
```

#### Step 4: Monitor

```bash
# Check status
az container show \
  --resource-group slackbot-rg \
  --name slackbot-container \
  --query instanceView.state

# View logs
az container logs \
  --resource-group slackbot-rg \
  --name slackbot-container \
  --follow
```

### DigitalOcean App Platform

#### Step 1: Push to Container Registry

```bash
# Login to DigitalOcean registry
doctl registry login

# Build and push
docker build -t slackbot-content-pipeline .
docker tag slackbot-content-pipeline registry.digitalocean.com/your-registry/slackbot:latest
docker push registry.digitalocean.com/your-registry/slackbot:latest
```

#### Step 2: Create App Spec

Create `.do/app.yaml`:

```yaml
name: slackbot-content-pipeline
region: nyc

services:
- name: slackbot
  image:
    registry_type: DOCR
    repository: slackbot
    tag: latest
  instance_count: 1
  instance_size_slug: professional-m

  envs:
  - key: APP_ENV
    value: production
  - key: SLACK_BOT_TOKEN
    value: ${SLACK_BOT_TOKEN}
    type: SECRET
  - key: SLACK_APP_TOKEN
    value: ${SLACK_APP_TOKEN}
    type: SECRET
  - key: SUPABASE_URL
    value: ${SUPABASE_URL}
    type: SECRET
  - key: SUPABASE_KEY
    value: ${SUPABASE_KEY}
    type: SECRET
  - key: GROQ_API_KEY
    value: ${GROQ_API_KEY}
    type: SECRET
  - key: TAVILY_API_KEY
    value: ${TAVILY_API_KEY}
    type: SECRET
  - key: UPSTASH_REDIS_REST_URL
    value: ${UPSTASH_REDIS_REST_URL}
    type: SECRET
  - key: UPSTASH_REDIS_REST_TOKEN
    value: ${UPSTASH_REDIS_REST_TOKEN}
    type: SECRET

  health_check:
    http_path: /health
    initial_delay_seconds: 30
    period_seconds: 10
    timeout_seconds: 5
    success_threshold: 1
    failure_threshold: 3
```

#### Step 3: Deploy

```bash
# Create app
doctl apps create --spec .do/app.yaml

# Get app ID
doctl apps list

# Add secrets via CLI
doctl apps update <app-id> --env-file .env
```

#### Step 4: Monitor

```bash
# View logs
doctl apps logs <app-id> --follow

# Check status
doctl apps get <app-id>
```

### Railway

#### Step 1: Install Railway CLI

```bash
npm install -g @railway/cli
railway login
```

#### Step 2: Initialize Project

```bash
# In project directory
railway init

# Link to existing project or create new
railway link
```

#### Step 3: Configure Environment Variables

```bash
# Add secrets from .env
railway variables set SLACK_BOT_TOKEN="xoxb-your-token"
railway variables set SLACK_APP_TOKEN="xapp-your-token"
railway variables set SUPABASE_URL="https://your-project.supabase.co"
railway variables set SUPABASE_KEY="your-key"
railway variables set GROQ_API_KEY="your-key"
railway variables set TAVILY_API_KEY="your-key"

# Or bulk import
railway variables set --from .env
```

#### Step 4: Deploy

```bash
# Deploy from Dockerfile
railway up

# Or connect GitHub and auto-deploy
railway link
```

#### Step 5: Monitor

```bash
# View logs
railway logs

# Check status
railway status
```

### Render

#### Step 1: Create render.yaml

Create `render.yaml`:

```yaml
services:
  - type: worker
    name: slackbot-content-pipeline
    env: docker
    dockerfilePath: ./Dockerfile
    dockerContext: .

    plan: standard

    envVars:
      - key: APP_ENV
        value: production
      - key: SLACK_BOT_TOKEN
        sync: false
      - key: SLACK_APP_TOKEN
        sync: false
      - key: SUPABASE_URL
        sync: false
      - key: SUPABASE_KEY
        sync: false
      - key: GROQ_API_KEY
        sync: false
      - key: TAVILY_API_KEY
        sync: false
      - key: UPSTASH_REDIS_REST_URL
        sync: false
      - key: UPSTASH_REDIS_REST_TOKEN
        sync: false
      - key: NOTION_SECRET_TOKEN
        sync: false
      - key: NOTION_DATABASE_ID
        sync: false

    healthCheckPath: /health

    autoDeploy: true
```

#### Step 2: Deploy via Dashboard

1. Go to https://dashboard.render.com
2. Click "New +" → "Blueprint"
3. Connect your Git repository
4. Render will detect `render.yaml`
5. Add environment variables in dashboard
6. Click "Apply"

#### Step 3: Monitor

View logs in Render dashboard or use CLI:

```bash
# Install Render CLI
brew install render

# View logs
render logs
```

## Database Setup

### Supabase Configuration

1. **Create Project**: Sign up at https://supabase.com

2. **Enable Extensions**:
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

3. **Run Schema**:
```bash
# Copy contents of create_tables_simple.sql
# Paste in Supabase SQL Editor
# Execute
```

4. **Verify Tables**:
```sql
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'public';
```

5. **Get Connection Details**:
   - Project URL: Settings → API → Project URL
   - Anon Key: Settings → API → anon/public key

### Database Backups

Enable automatic backups in Supabase:
- Settings → Database → Enable Point-in-Time Recovery

## Monitoring and Logging

### Application Logs

**Docker Compose**:
```bash
docker-compose logs -f slackbot
```

**AWS ECS**:
```bash
aws logs tail /ecs/slackbot --follow
```

**GCP**:
```bash
gcloud logging read "resource.type=cloud_run_revision" --limit 50 --format json
```

### Health Monitoring

Add health check endpoint (optional enhancement):

```python
# In main.py
from flask import Flask, jsonify
health_app = Flask(__name__)

@health_app.route('/health')
def health():
    return jsonify({"status": "healthy"}), 200

# Run in separate thread
import threading
threading.Thread(target=lambda: health_app.run(host='0.0.0.0', port=8080)).start()
```

### Metrics to Monitor

- **Container Status**: Running/Stopped
- **Memory Usage**: Should stay under 4GB
- **CPU Usage**: Normal: 10-30%, Spike during processing: up to 80%
- **Log Errors**: Search for "ERROR" or "CRITICAL" level logs
- **Slack API Rate Limits**: Monitor for 429 responses
- **Processing Times**: Track batch completion times

### Alerting

Set up alerts for:
- Container restarts
- High memory usage (>90%)
- Error rate spikes
- Slack command failures
- Database connection errors

## Security Best Practices

### 1. Secrets Management

**Never commit secrets to Git**:
```bash
# Verify .env is in .gitignore
git check-ignore .env  # Should output: .env
```

**Use platform-specific secret managers**:
- AWS: Secrets Manager or Parameter Store
- GCP: Secret Manager
- Azure: Key Vault
- Render/Railway: Built-in environment variables

### 2. Network Security

**Restrict Outbound Traffic**:
- Allow only necessary domains (Slack, Supabase, Groq, Tavily, Upstash)
- Use firewall rules or security groups

**Use HTTPS Only**:
- All API calls use HTTPS by default
- Verify SSL certificates

### 3. Container Security

**Run as Non-Root User**:
```dockerfile
# Already configured in Dockerfile
USER appuser
```

**Keep Base Images Updated**:
```bash
# Regularly rebuild with latest python:3.10-slim
docker build --no-cache -t slackbot-content-pipeline .
```

**Scan for Vulnerabilities**:
```bash
# Use Docker scan
docker scan slackbot-content-pipeline:latest

# Or Trivy
trivy image slackbot-content-pipeline:latest
```

### 4. API Key Rotation

Rotate keys every 90 days:
1. Generate new API keys
2. Update secrets in platform
3. Restart service
4. Revoke old keys

### 5. Access Control

**Limit Slack Bot Permissions**:
- Only grant required OAuth scopes
- Review permissions quarterly

**Database Access**:
- Use service role key, not admin key
- Enable Row-Level Security (RLS) in Supabase

## Troubleshooting

### Container Won't Start

**Check logs**:
```bash
docker logs slackbot
```

**Common issues**:
- Missing environment variables
- Invalid API keys
- Database connection failure
- Port conflicts (if running locally)

**Solutions**:
```bash
# Verify all required env vars are set
docker exec slackbot env | grep SLACK

# Test database connection
docker exec slackbot python -c "from app.database import Database; db = Database(); print(db.get_batch('test'))"
```

### High Memory Usage

**Check memory**:
```bash
docker stats slackbot
```

**Solutions**:
- Reduce EMBEDDING_BATCH_SIZE
- Reduce MAX_CLUSTERS_TO_PROCESS
- Increase container memory limit
- Enable Redis caching for embeddings

### Slow Processing

**Potential causes**:
- No Redis cache (embeddings recomputed)
- Large keyword batches
- Slow API responses
- Limited CPU

**Solutions**:
- Configure Upstash Redis
- Reduce MAX_KEYWORDS_PER_BATCH
- Increase CPU allocation
- Check API rate limits

### Slack Commands Not Responding

**Verify Slack configuration**:
- Socket Mode enabled
- App-Level Token valid
- Bot token valid
- Slash commands configured

**Check bot connection**:
```bash
# Look for "⚡ Bolt app is running!"
docker logs slackbot | grep "Bolt app"
```

### Database Errors

**Test connection**:
```bash
# From container
docker exec -it slackbot python -c "
from app.database import Database
db = Database()
result = db.execute('SELECT version()')
print(result)
"
```

**Check pgvector**:
```sql
-- In Supabase SQL Editor
SELECT * FROM pg_extension WHERE extname = 'vector';
```

### PDF Generation Failures

**Check reports directory**:
```bash
# Verify directory exists and is writable
docker exec slackbot ls -la /app/reports
```

**Check disk space**:
```bash
df -h
```

### Notion Export Failures

**Verify configuration**:
- Token is valid (starts with `ntn_`)
- Database ID is correct (32-character hex string)
- Database is shared with integration

**Test connection**:
```python
from notion_client import Client
client = Client(auth="ntn_your_token")
db = client.databases.retrieve(database_id="your_db_id")
print(db['title'])
```

## Production Checklist

Before going live:

- [ ] All environment variables configured
- [ ] Database schema deployed to Supabase
- [ ] Slack app configured and installed
- [ ] Local Docker test successful
- [ ] Container deployed to cloud platform
- [ ] Health checks passing
- [ ] Logs accessible and monitored
- [ ] Backup strategy in place
- [ ] Security scan completed
- [ ] Documentation updated
- [ ] Team trained on monitoring
- [ ] Incident response plan ready

## Rollback Procedure

If deployment fails:

1. **Immediate rollback**:
```bash
# Docker Compose
docker-compose down
docker-compose up -d --force-recreate

# AWS ECS
aws ecs update-service --cluster slackbot-cluster --service slackbot-service --task-definition slackbot-content-pipeline:PREVIOUS_VERSION

# GCP Cloud Run
gcloud run services update-traffic slackbot --to-revisions=slackbot-00002-abc=100
```

2. **Investigate issue**:
- Check logs for errors
- Verify environment variables
- Test database connectivity

3. **Fix and redeploy**:
- Address root cause
- Test locally
- Deploy again

## Support

For deployment assistance:
- Review logs first
- Check this guide
- Verify configuration against checklist
- Contact development team

## Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [AWS ECS Guide](https://docs.aws.amazon.com/ecs/)
- [Google Cloud Run Guide](https://cloud.google.com/run/docs)
- [Azure Container Instances](https://docs.microsoft.com/azure/container-instances/)
- [Supabase Documentation](https://supabase.com/docs)
- [Slack API Documentation](https://api.slack.com/)
