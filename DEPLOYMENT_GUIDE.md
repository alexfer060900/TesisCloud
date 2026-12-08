# Deployment Guide - Plataforma Judicial

## Prerequisites

- Docker and Docker Compose installed
- PostgreSQL 15+ (or use Docker)
- Caddy (included via docker-compose)

## Production Deployment

### 1. Environment Setup

Copy the production environment example:

```bash
cp .env.prod.example .env.prod
```

Edit `.env.prod` with your actual values:
- `DATABASE_URL`: Update if using a different DB host/credentials
- `SECRET_KEY`: Generate a secure random string
- `GOOGLE_API_KEY`: Your Google Gemini API key
- `HUGGINGFACE_TOKEN`: Your HuggingFace token for pyannote
- `BACKEND_CORS_ORIGINS`: Your production domain

### 2. Start the Services

```bash
docker-compose -f docker-compose.prod.yml up -d
```

This will start:
- **backend**: FastAPI application on port 8000
- **db**: PostgreSQL database
- **caddy**: HTTP/HTTPS reverse proxy

### 3. Verify Deployment

Check that the services are running:

```bash
docker-compose -f docker-compose.prod.yml ps
```

Access the API at `http://localhost:8000` or through Caddy at your domain.

### 4. Running Migrations

To run database migrations in production:

```bash
docker-compose -f docker-compose.prod.yml exec backend alembic upgrade head
```

### 5. Health Check

```bash
curl http://localhost:8000/health
```

Expected response: `{"status": "ok", "service": "plataforma-judicial"}`

### 6. Stopping Services

```bash
docker-compose -f docker-compose.prod.yml down
```

### 7. Production Considerations

- **HTTPS**: Caddy will automatically provision HTTPS certificates if you configure DNS properly
- **Backups**: The PostgreSQL data volume is at `postgres_data`. Back up regularly.
- **Logs**: Caddy logs are persisted in `caddy_data`
- **Audio files**: Stored in `./plataforma-judicial/backend/audio_uploads`
- **Environment**: Always use `.env.prod`, never `.env` directly in production