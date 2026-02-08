# Tesseract - Technology Stack Recommendations

## Summary Table

| Category | Recommendation | Runner-Up |
|---|---|---|
| Web Scraping | Playwright + Scrapy | BeautifulSoup + httpx |
| Database (Relational) | PostgreSQL 16 | - |
| Database (Graph) | Neo4j Community | - |
| Search Engine | Meilisearch | Typesense |
| Backend Framework | FastAPI + Celery | - |
| Frontend Framework | SvelteKit | Next.js |
| Mapping | MapLibre GL JS + OpenStreetMap | Leaflet |
| Hosting | Railway (MVP) → AWS (scale) | DigitalOcean |

---

## 1. Web Scraping: Playwright + Scrapy

### Recommendation
Use **Playwright** (via `playwright-python`) as the primary browser automation tool, with **Scrapy** for structured crawling of simpler HTML sites.

### Reasoning
- **Playwright** handles JavaScript-heavy government sites (many Australian gov sites use React/Angular). It supports Chromium, Firefox, and WebKit with a single API.
- **Scrapy** excels at structured, large-scale crawling with built-in rate limiting, retry logic, and robots.txt compliance. Use it for HTML-heavy sites (council archives, PDF indexes).
- The combination covers both use cases: dynamic JS rendering (Playwright) and efficient bulk crawling (Scrapy).
- `scrapy-playwright` integration exists to use Playwright as a Scrapy download handler.

### Cost Analysis
- **Development**: Both are free, open-source Python libraries.
- **Running costs**: Playwright is heavier (headless browser), but scrapers run on a schedule, not continuously.
- **Maintenance**: Scrapers are inherently fragile — budget time for monitoring and fixing when sites change.

### Implementation Notes
- Use `playwright-python` async API to match FastAPI's async patterns.
- Implement a base scraper class with: rate limiting, robots.txt checking, response caching, error logging, and retry logic.
- Store raw HTML/PDF alongside extracted data for audit trail.
- Use Celery Beat for scheduled scraping jobs.

### Migration Path
If scraping volume becomes very large, add Scrapy Cloud or a dedicated scraping cluster. The base scraper abstraction makes swapping implementations straightforward.

---

## 2. Database (Relational): PostgreSQL 16

### Recommendation
**PostgreSQL 16** as the primary relational database.

### Reasoning
- Industry standard, battle-tested, free.
- Native JSON/JSONB support for semi-structured scraped data.
- PostGIS extension for geospatial queries (electorate boundaries, address matching).
- Full-text search built in (good enough for initial needs before Meilisearch).
- Excellent Python ecosystem (SQLAlchemy, asyncpg, Alembic for migrations).
- Time-series queries via native date/range types and partitioning.

### Cost Analysis
- **Development**: Free. Extensive documentation and community.
- **Running costs**: ~$15-25/month for managed instance (Railway/DigitalOcean), or free tier on Neon/Supabase for early development.
- **Maintenance**: Low. Auto-vacuum, mature tooling.

### Implementation Notes
- Use **Alembic** for schema migrations.
- Use **asyncpg** via SQLAlchemy 2.0 async engine for FastAPI compatibility.
- Enable PostGIS extension from day one for electorate boundary queries.
- Implement audit logging via PostgreSQL triggers (every row change tracked with timestamp and source).
- Use JSONB columns for raw scraped data alongside normalized columns.

### Schema Design Principles
- Every record has: `source_url`, `source_accessed_at`, `confidence_score`, `created_at`, `updated_at`.
- Soft deletes with `deleted_at` column — never lose data.
- Separate `raw_data` JSONB column preserving original scraped content.

---

## 3. Database (Graph): Neo4j Community Edition

### Recommendation
**Neo4j Community Edition** for relationship modelling.

### Reasoning
- The core value proposition of Tesseract is *relationships* — who donated to whom, who voted with whom, who serves on which boards. This is precisely what graph databases excel at.
- Neo4j is the most mature graph database with the best Python driver and visualization tools.
- Cypher query language is intuitive for relationship queries: `MATCH (p:Person)-[:DONATED_TO]->(party:Party) WHERE p.name = "John Smith" RETURN p, party`
- Built-in graph algorithms (community detection, centrality, shortest path) enable powerful analysis.
- Neo4j Bloom provides out-of-the-box graph visualization.

### Why Dual Database (PostgreSQL + Neo4j)?
- PostgreSQL for structured data, audit trails, full-text search, geospatial queries, and as the system of record.
- Neo4j for relationship queries, network analysis, and visualization — synced from PostgreSQL.
- Considered alternatives:
  - **SurrealDB**: Too immature for production; multi-model but master of none.
  - **EdgeDB**: Interesting but small ecosystem; graph queries less powerful than Cypher.
  - **Apache AGE** (PostgreSQL extension): Cypher-compatible but limited tooling and visualization.

### Cost Analysis
- **Development**: Community Edition is free (GPL). Neo4j AuraDB Free tier available for prototyping.
- **Running costs**: Self-hosted ~$0 (runs on same server as PostgreSQL for MVP). AuraDB Free: 200K nodes, 400K relationships — enough for Melbourne MVP.
- **Maintenance**: Moderate. Need sync logic between PostgreSQL and Neo4j.

### Implementation Notes
- PostgreSQL is the source of truth. Neo4j is a *projection* for relationship queries.
- Sync via event-driven updates: when a relationship is created in PostgreSQL, publish to Neo4j.
- Keep Neo4j schema simple initially: `Person`, `Entity`, `Meeting`, `Vote`, `Donation` nodes with typed relationships.
- Use `neo4j` Python async driver.

---

## 4. Search Engine: Meilisearch

### Recommendation
**Meilisearch** as the dedicated search engine.

### Reasoning
- Typo-tolerant, fast (<50ms), and requires minimal configuration.
- MIT licensed — no licensing concerns.
- Built-in faceted search (filter by party, electorate, entity type, date range).
- Supports geospatial filtering (search within electorate boundaries).
- Excellent developer experience — dashboard UI, simple REST API.
- Written in Rust — small binary, low resource usage. Perfect for budget-conscious MVP.
- Multi-language support handles Australian names well.

### Why Not Typesense?
- Typesense requires all data in RAM — expensive at scale.
- GPL license is more restrictive.
- Meilisearch's LMDB storage handles larger datasets on modest hardware.

### Why Not Elasticsearch?
- Overkill for MVP scale. Heavy resource usage (~2GB+ RAM minimum).
- Complex to configure and maintain. Save for national scale if needed.

### Cost Analysis
- **Development**: Free, open-source. Docker image available.
- **Running costs**: ~$0 self-hosted (256MB RAM sufficient for MVP). Meilisearch Cloud starts at $30/month.
- **Maintenance**: Very low. Near-zero configuration.

### Implementation Notes
- Index people, entities, policies, and events as separate Meilisearch indexes.
- Use facets for: party, electorate, entity type, date range, data source.
- Enable geo filtering for "who represents this location" queries.
- Sync from PostgreSQL via background worker (Celery task after data updates).
- Start with PostgreSQL full-text search initially; add Meilisearch when you have enough data to benefit.

---

## 5. Backend Framework: FastAPI + Celery

### Recommendation
**FastAPI** as the web framework, **Celery** with **Redis** as the task queue.

### Reasoning
- FastAPI: Async Python, automatic OpenAPI docs, type-safe with Pydantic, excellent performance.
- You're already familiar with FastAPI — no learning curve overhead.
- Celery handles long-running scraper jobs, data processing, and sync tasks.
- Redis serves as both Celery broker and application cache.

### Why Not Alternatives?
- **Django**: More opinionated, heavier. Admin panel is nice but we need custom UI.
- **Litestar**: Newer, smaller ecosystem. FastAPI's ecosystem is much larger.
- **Go/Rust**: Faster runtime but slower development velocity for a solo/small team.

### Cost Analysis
- **Development**: Free. FastAPI + Celery are well-documented.
- **Running costs**: Redis ~$5-10/month managed, or free with self-hosted.
- **Maintenance**: Low. Mature ecosystem.

### Implementation Notes
- Use **Pydantic v2** for data validation (settings, API schemas, scraper output).
- Use **SQLAlchemy 2.0** async ORM with Alembic migrations.
- Celery Beat for scheduled scraper runs.
- Structure: `api/` (endpoints), `scrapers/` (data collection), `models/` (database), `services/` (business logic).
- Use FastAPI dependency injection for database sessions, auth, etc.

### Architecture

```
[Client] → [FastAPI API] → [PostgreSQL] ←→ [Neo4j]
                ↓                ↑
            [Redis] → [Celery Workers] → [Scrapers]
                              ↓
                        [Meilisearch]
```

---

## 6. Frontend Framework: SvelteKit

### Recommendation
**SvelteKit** as the frontend framework.

### Reasoning
- **Performance**: Ships 40-60% less JavaScript than Next.js/Nuxt. Critical for map-heavy, data-dense pages.
- **SEO**: Full SSR/SSG support. Server-side rendering ensures search engines index all public profiles.
- **Developer experience**: Less boilerplate than React. Reactive by default.
- **Bundle size**: Smaller bundles = faster load times on mobile. Important for civic tool accessibility.
- **Built-in features**: File-based routing, server-side data loading, form actions.

### Why Not Next.js?
- Next.js has a larger ecosystem, but SvelteKit's smaller bundle sizes matter for data-dense visualizations.
- React's virtual DOM overhead is noticeable with complex graph visualizations and maps.
- Vercel lock-in concerns with Next.js (though deployable elsewhere).

### Why Not Nuxt?
- Vue ecosystem is smaller than both React and Svelte for visualization libraries.
- No significant advantage over SvelteKit for this use case.

### Cost Analysis
- **Development**: Free. Growing but smaller ecosystem than React — may need to write some components.
- **Running costs**: Static pages served from CDN ($0). SSR on same server as API.
- **Maintenance**: Low. Svelte 5 (runes) is stable. SvelteKit 2 is production-ready.

### Implementation Notes
- Use SvelteKit's server-side rendering for SEO-critical pages (profiles, policies).
- Client-side rendering for interactive dashboards (maps, graphs).
- D3.js for custom graph visualizations (works great with Svelte).
- Map library integration (see Mapping section below).

---

## 7. Mapping: MapLibre GL JS + OpenStreetMap

### Recommendation
**MapLibre GL JS** with **OpenStreetMap** tiles, plus custom boundary overlays.

### Reasoning
- **MapLibre GL JS**: Open-source fork of Mapbox GL JS. WebGL-powered, smooth vector tile rendering.
- **Free**: No per-request API costs. Critical for a civic tool where every user sees the map.
- **Custom styling**: Full control over map appearance (highlight electorates, ward boundaries).
- **Vector tiles**: Efficient rendering of complex boundary polygons.
- **GeoJSON support**: AEC and VEC boundary data is available as shapefiles → convertible to GeoJSON.

### Why Not Mapbox?
- Mapbox charges per map load ($5 per 1,000 loads after free tier). At civic-tool scale, this adds up fast.
- MapLibre is a fork of Mapbox GL JS v1 — same quality, no cost.

### Why Not Google Maps?
- Expensive ($7 per 1,000 loads). Restrictive terms of service. Less customizable.

### Why Not Leaflet?
- Leaflet is simpler but uses raster tiles (slower, less customizable). MapLibre's vector rendering is superior for boundary visualization.

### Cost Analysis
- **Development**: Free. MapLibre GL JS is open-source (BSD).
- **Running costs**: Tile hosting via free providers (OpenFreeMap, Stadia Maps free tier, or self-hosted with OpenMapTiles).
- **Maintenance**: Low. Stable project with active community.

### Implementation Notes
- Convert AEC/VEC shapefiles to GeoJSON or vector tiles (using `tippecanoe`).
- Overlay federal electorate, state electorate, and council ward boundaries.
- Implement geolocation: "Who represents me?" → user location → intersect with boundaries.
- Use Svelte wrapper: `svelte-maplibre` or direct MapLibre GL JS integration.
- Pre-process boundaries to multiple zoom levels for performance.

---

## 8. Hosting: Railway (MVP) → AWS (Scale)

### Recommendation
**Railway** for MVP development and initial launch. Migrate to **AWS** when scaling nationally.

### Reasoning
- **Railway**: Simple, developer-friendly PaaS. Deploy from GitHub. Built-in PostgreSQL, Redis. No DevOps overhead.
- **AWS**: Full control at scale. ECS/Fargate for containers, RDS for PostgreSQL, ElastiCache for Redis. But significant DevOps complexity.
- Starting on Railway lets you focus on the product, not infrastructure.

### Cost Analysis (Railway MVP)
- **PostgreSQL**: $5-20/month (1GB-8GB storage)
- **Redis**: $5-10/month
- **API Server**: $5-20/month (based on usage)
- **Celery Worker**: $5-15/month
- **Neo4j**: Self-hosted on same Railway instance or AuraDB Free
- **Meilisearch**: Self-hosted on Railway
- **Total MVP**: ~$50-100/month

### Cost Analysis (AWS National Scale)
- **RDS PostgreSQL**: $50-200/month
- **ElastiCache Redis**: $30-50/month
- **ECS Fargate**: $50-150/month
- **Neo4j AuraDB Pro**: $65+/month
- **Meilisearch Cloud**: $30+/month
- **CloudFront CDN**: $10-30/month
- **Total National**: ~$300-700/month

### Migration Path
1. **Now**: Railway with Docker Compose for local dev.
2. **Launch**: Railway production deployment.
3. **Growth**: Dockerized services move to AWS ECS/Fargate with minimal code changes.
4. **Scale**: Add CloudFront CDN, RDS read replicas, managed Neo4j.

### Implementation Notes
- Use **Docker Compose** for local development (PostgreSQL, Neo4j, Redis, Meilisearch all in containers).
- Railway deploys from Dockerfile — same containers run locally and in production.
- GitHub Actions for CI/CD pipeline.
- Environment variables for all configuration (12-factor app).
