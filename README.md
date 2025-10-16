# Slackbot Content Pipeline

A production-ready Slack bot that transforms keyword lists into comprehensive content strategies using AI-powered semantic analysis, clustering, web research, and automated reporting.

## Overview

This intelligent Slack bot helps content teams, marketers, and strategists by:

- Processing bulk keyword lists (up to 1000 keywords per batch)
- Generating semantic embeddings and clustering related keywords
- Researching each cluster using web search APIs
- Creating detailed content outlines with AI-powered LLMs
- Generating professional PDF reports
- Exporting results to Notion for team collaboration
- Providing interactive Slack commands for easy management

## Architecture

```
┌─────────────────┐
│   Slack User    │
└────────┬────────┘
         │
         v
┌─────────────────────────────────────────┐
│        Slack Bot (Socket Mode)          │
│  ┌─────────────────────────────────┐   │
│  │  Command Handlers                │   │
│  │  /process, /history, /export     │   │
│  └─────────────────────────────────┘   │
└─────────────┬───────────────────────────┘
              │
              v
┌─────────────────────────────────────────┐
│         Core Services Layer             │
│  ┌───────────┐  ┌──────────────┐       │
│  │ Embedding │  │  Clustering  │       │
│  │  Service  │  │   Service    │       │
│  └───────────┘  └──────────────┘       │
│  ┌───────────┐  ┌──────────────┐       │
│  │ Web Search│  │  LLM Service │       │
│  │  Service  │  │  (Outlines)  │       │
│  └───────────┘  └──────────────┘       │
│  ┌───────────┐  ┌──────────────┐       │
│  │   Report  │  │    Notion    │       │
│  │  Service  │  │   Service    │       │
│  └───────────┘  └──────────────┘       │
└─────────────┬───────────────────────────┘
              │
              v
┌─────────────────────────────────────────┐
│        Data & Cache Layer               │
│  ┌──────────────┐  ┌──────────────┐    │
│  │  Supabase    │  │ Upstash Redis│    │
│  │  (Postgres)  │  │   (Cache)    │    │
│  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────┘
```

## Features

### Core Functionality

- **Bulk Keyword Processing**: Handle up to 1000 keywords per batch with intelligent batching
- **Semantic Analysis**: Generate 384-dimensional embeddings using sentence-transformers
- **Smart Clustering**: HDBSCAN and KMeans algorithms for optimal keyword grouping
- **Web Research**: Automated content research using Tavily search API
- **AI-Powered Outlines**: Generate detailed content outlines with Groq LLM
- **Professional Reports**: Create downloadable PDF reports with full analysis
- **Redis Caching**: Fast embedding and search result caching with Upstash
- **Vector Storage**: Efficient vector database using Supabase pgvector

### Interactive Commands

- `/process` - Process keyword lists from uploaded files or pasted text
- `/history` - View past processed batches with status and actions
- `/regenerate-outline` - Regenerate outlines for specific clusters
- `/export-notion` - Export batch results to Notion workspace
- Interactive buttons for downloading reports and viewing details

### Integrations

- **Slack**: Native Socket Mode integration with rich message formatting
- **Notion**: Export results to Notion databases for team collaboration
- **Groq LLM**: High-performance AI content generation
- **Tavily**: Real-time web search for content research
- **Supabase**: Scalable PostgreSQL database with vector support
- **Upstash Redis**: Serverless Redis for caching

## Prerequisites

- Python 3.10 or higher
- Docker and Docker Compose (for containerized deployment)
- Active accounts and API keys for:
  - Slack (Bot Token, App Token)
  - Supabase (URL, Anon Key)
  - Groq (API Key)
  - Tavily (API Key)
  - Upstash Redis (URL, Token) - Optional but recommended
  - Notion (Secret Token, Database ID) - Optional

## Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd slackbot-content-pipeline
```

### 2. Configure Environment Variables

```bash
cp .env.example .env
# Edit .env with your actual API keys and tokens
```

Required environment variables:
```env
SLACK_BOT_TOKEN=xoxb-your-bot-token
SLACK_APP_TOKEN=xapp-your-app-token
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-supabase-key
GROQ_API_KEY=your-groq-key
TAVILY_API_KEY=your-tavily-key
```

### 3. Set Up Database

Run the SQL schema in your Supabase project:

```bash
# Execute create_tables_simple.sql in Supabase SQL Editor
```

The schema creates tables for:
- `batches` - Track processing batches
- `keywords` - Store keywords with embeddings
- `clusters` - Store cluster information
- `outlines` - Store generated content outlines

### 4. Deploy with Docker (Recommended)

```bash
# Build and start the container
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the container
docker-compose down
```

### 5. Local Development Setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the bot
python main.py
```

## Configuration

### Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `SLACK_BOT_TOKEN` | Yes | Slack Bot User OAuth Token (xoxb-...) |
| `SLACK_APP_TOKEN` | Yes | Slack App-Level Token (xapp-...) |
| `SLACK_SIGNING_SECRET` | No | Slack Signing Secret for verification |
| `SUPABASE_URL` | Yes | Supabase project URL |
| `SUPABASE_KEY` | Yes | Supabase anon/public key |
| `UPSTASH_REDIS_REST_URL` | No | Upstash Redis REST URL |
| `UPSTASH_REDIS_REST_TOKEN` | No | Upstash Redis token |
| `GROQ_API_KEY` | Yes | Groq API key for LLM |
| `GROQ_MODEL` | No | Model name (default: openai/gpt-oss-20b) |
| `TAVILY_API_KEY` | Yes | Tavily search API key |
| `NOTION_SECRET_TOKEN` | No | Notion integration token |
| `NOTION_DATABASE_ID` | No | Notion database ID for exports |
| `MAX_KEYWORDS_PER_BATCH` | No | Max keywords per batch (default: 1000) |
| `EMBEDDING_BATCH_SIZE` | No | Embedding batch size (default: 32) |
| `CACHE_TTL_SECONDS` | No | Cache TTL in seconds (default: 86400) |
| `MAX_SEARCH_RESULTS` | No | Max search results per cluster (default: 5) |
| `MAX_CLUSTERS_TO_PROCESS` | No | Max clusters per batch (default: 10) |
| `PDF_REPORTS_DIR` | No | Directory for PDF reports (default: reports) |

### Slack App Configuration

1. Create a new Slack app at https://api.slack.com/apps
2. Enable Socket Mode and generate App-Level Token
3. Add Bot Token Scopes:
   - `app_mentions:read`
   - `channels:history`
   - `channels:read`
   - `chat:write`
   - `commands`
   - `files:write`
   - `im:history`
   - `im:read`
   - `im:write`
   - `users:read`
4. Create slash commands:
   - `/process` - Process keyword lists
   - `/history` - View processing history
   - `/regenerate-outline` - Regenerate content outlines
   - `/export-notion` - Export to Notion
5. Enable Event Subscriptions:
   - `app_mention`
   - `message.im`
6. Install app to workspace

### Notion Integration Setup

1. Create a Notion integration at https://www.notion.so/my-integrations
2. Create a database in Notion with these properties:
   - `Name` (Title) - Required
   - `Status` (Select) - Optional
   - `Keywords Count` (Number) - Optional
   - `Clusters Count` (Number) - Optional
   - `Processed Date` (Date) - Optional
   - `User` (Text) - Optional
3. Share the database with your integration
4. Copy the database ID from the URL:
   ```
   https://notion.so/workspace/DATABASE_ID?v=...
   ```
5. Add to `.env`:
   ```env
   NOTION_SECRET_TOKEN=ntn_your_token_here
   NOTION_DATABASE_ID=your_database_id_here
   ```

## Usage Guide

### Processing Keywords

**Method 1: Upload File**
```
1. Type /process in Slack
2. Upload a text file with keywords (one per line)
3. Bot will process and send progress updates
```

**Method 2: Paste Text**
```
1. Type /process in Slack
2. Paste keywords directly into the modal
3. Submit to start processing
```

**Processing Steps:**
1. Keyword extraction and validation
2. Semantic embedding generation (cached in Redis)
3. Clustering analysis (HDBSCAN → KMeans fallback)
4. Web search for each cluster (cached in Redis)
5. AI-powered outline generation
6. PDF report creation
7. Results sent to Slack with download button

### Viewing History

```
/history
```

Shows all your processed batches with:
- Batch ID and timestamp
- Keyword and cluster counts
- Processing status
- Action buttons (View Details, Download Report, Export to Notion)

### Regenerating Outlines

```
/regenerate-outline batch_id=abc123 cluster=1
```

Regenerates the content outline for a specific cluster using fresh web search data.

### Exporting to Notion

**Method 1: From history**
```
1. Type /history
2. Click "Export to Notion" button for desired batch
```

**Method 2: Direct command**
```
/export-notion batch_id=abc123
```

Creates a Notion page with:
- Batch overview and statistics
- All clusters with keywords
- Generated outlines
- Search sources and links

## Deployment

### Docker Deployment

The application is production-ready with Docker:

```bash
# Build image
docker build -t slackbot-content-pipeline:latest .

# Run with docker-compose
docker-compose up -d

# View logs
docker-compose logs -f slackbot

# Scale resources (edit docker-compose.yml)
deploy:
  resources:
    limits:
      cpus: '2'
      memory: 4G
```

### Cloud Platform Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed guides on:
- AWS ECS/Fargate
- Google Cloud Run
- Azure Container Instances
- DigitalOcean App Platform
- Railway
- Render

### Health Checks

The Docker container includes health checks:
```bash
# Check container health
docker ps
# STATUS should show "healthy"
```

## Project Structure

```
slackbot-content-pipeline/
├── app/
│   ├── config.py                 # Configuration management
│   ├── database.py               # Database connection
│   ├── models.py                 # Pydantic data models
│   ├── handlers/
│   │   ├── commands.py           # Slash command handlers
│   │   ├── messages.py           # Message handlers
│   │   ├── modals.py            # Modal handlers
│   │   └── actions.py           # Button action handlers
│   └── services/
│       ├── batch_service.py      # Batch management
│       ├── keyword_processor.py  # Keyword extraction
│       ├── embedding_service.py  # Semantic embeddings
│       ├── clustering_service.py # Keyword clustering
│       ├── web_search_service.py # Tavily integration
│       ├── llm_service.py        # Groq LLM integration
│       ├── outline_service.py    # Outline generation
│       ├── report_service.py     # PDF generation
│       ├── notion_service.py     # Notion integration
│       ├── cache_service.py      # Redis caching
│       ├── slack_service.py      # Slack utilities
│       └── slack_formatting_service.py
├── reports/                      # Generated PDF reports
├── main.py                       # Application entry point
├── requirements.txt              # Python dependencies
├── Dockerfile                    # Production container image
├── docker-compose.yml            # Docker orchestration
├── .env.example                  # Environment template
├── .dockerignore                 # Docker build exclusions
├── .gitignore                    # Git exclusions
├── create_tables_simple.sql      # Database schema
├── QUICK_START_GUIDE.md         # Quick start guide
└── README.md                     # This file
```

## Troubleshooting

### Bot not responding to commands

1. Check bot is running: `docker-compose ps` or `python main.py`
2. Verify Socket Mode is enabled in Slack app settings
3. Check environment variables are set correctly
4. Review logs: `docker-compose logs -f slackbot`

### Database connection errors

1. Verify Supabase URL and key are correct
2. Check database tables exist (run create_tables_simple.sql)
3. Ensure pgvector extension is enabled in Supabase
4. Test connection with Supabase dashboard

### Embedding/Clustering issues

1. Check Redis is accessible (if configured)
2. Verify sentence-transformers model downloads successfully
3. Ensure sufficient memory for embeddings (4GB recommended)
4. Review clustering parameters in config.py

### PDF generation failures

1. Check reports directory exists and is writable
2. Verify ReportLab dependencies are installed
3. Ensure sufficient disk space for reports
4. Check PDF_REPORTS_DIR environment variable

### Notion export errors

1. Verify Notion token has correct permissions
2. Check database ID is correct (not full URL)
3. Ensure database is shared with integration
4. Verify database has required properties

## API Rate Limits

- **Groq**: 30 requests/minute (varies by plan)
- **Tavily**: 1000 requests/month (free tier)
- **Slack**: Standard rate limits apply
- **Notion**: 3 requests/second per integration

## Performance

- **Batch Processing**: ~1-2 minutes per 100 keywords
- **Embedding Generation**: ~50 keywords/second (with caching)
- **Clustering**: <5 seconds for 1000 keywords
- **Web Search**: ~2-3 seconds per cluster
- **Outline Generation**: ~5-10 seconds per cluster
- **PDF Generation**: ~2-5 seconds

## Security

- Non-root container user (UID 1000)
- Secrets managed via environment variables
- No hardcoded credentials
- HTTPS for all external API calls
- Redis cache with TTL expiration
- Input validation and sanitization

## Contributing

This is a production-ready internal tool. For bugs or feature requests, please contact the development team.

## License

Proprietary - Internal Use Only

## Support

For issues or questions:
1. Check logs: `docker-compose logs -f`
2. Review this README and QUICK_START_GUIDE.md
3. Check environment variables and configuration
4. Contact development team

## Version

Current Version: 0.0.2

## Changelog

### v0.0.2
- Added Notion integration for exporting results
- Added /history command to view past batches
- Added /regenerate-outline command
- Added interactive action buttons
- Improved error handling and logging
- Production-ready Docker deployment

### v0.0.1
- Initial release with core functionality
- Keyword processing and clustering
- Web search and outline generation
- PDF report generation
- Basic Slack integration
