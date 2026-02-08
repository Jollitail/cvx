# Tesseract

A civic transparency platform that tracks government officials, their decisions, relationships, and financial connections using publicly available data.

**MVP Target:** Melbourne, Australia — covering Melbourne City Council, relevant Victorian state MPs, and federal MPs in Melbourne electorates.

## Architecture

```
[SvelteKit Frontend] → [FastAPI Backend] → [PostgreSQL + PostGIS]
                                      ↓          ↕
                                   [Redis] → [Celery Workers] → [Scrapers]
                                      ↓          ↓
                                [Meilisearch]  [Neo4j]
```

## Quick Start (Local Development)

```bash
# Prerequisites: Docker, Docker Compose, Python 3.12+

# Start infrastructure services
docker compose up -d

# Set up Python environment
cd backend
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -e ".[dev]"

# Run database migrations
alembic upgrade head

# Start the API server
uvicorn tesseract.main:app --reload --host 0.0.0.0 --port 8000

# API docs available at http://localhost:8000/docs
```

## Project Structure

```
tesseract/
├── docs/                    # Architecture docs, research, data source audit
├── backend/                 # FastAPI + Celery backend
│   ├── src/tesseract/       # Main application package
│   │   ├── api/             # API routes
│   │   ├── db/              # Database connections and session management
│   │   ├── models/          # SQLAlchemy models
│   │   ├── scrapers/        # Data collection scrapers
│   │   └── services/        # Business logic
│   ├── alembic/             # Database migrations
│   └── tests/               # Test suite
├── frontend/                # SvelteKit frontend (coming soon)
├── docker-compose.yml       # Local dev infrastructure
└── .gitignore
```

## Data Sources

See [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) for the complete audit of Melbourne data sources.

## Technology Stack

See [docs/TECH_STACK.md](docs/TECH_STACK.md) for detailed stack recommendations and reasoning.

## Entity Resolution

See [docs/ENTITY_RESOLUTION.md](docs/ENTITY_RESOLUTION.md) for the entity matching strategy.

## License

TBD — Core platform will be open source. Scraper implementations may be kept private to prevent gaming.
