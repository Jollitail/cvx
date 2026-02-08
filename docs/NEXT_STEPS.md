# Tesseract - Next Steps Roadmap

## Phase 2: Foundation Build (Next Session)

### 2.1 Local Development Environment
- [ ] Verify Docker Compose starts all services (PostgreSQL, Neo4j, Redis, Meilisearch)
- [ ] Install Python dependencies and verify imports
- [ ] Run initial Alembic migration to create database tables
- [ ] Verify FastAPI starts and `/health` endpoint responds
- [ ] Verify Neo4j browser accessible at localhost:7474

### 2.2 First Scraper — Melbourne City Council Meeting Minutes
- [ ] Build `MccMeetingScraper` extending `BaseScraper`
- [ ] Use Playwright to navigate meeting archive pages
- [ ] Download PDF minutes and agendas
- [ ] Extract text from PDFs using `pdfplumber`
- [ ] Parse: meeting date, attendees, agenda items
- [ ] Store raw data in `source_records` table
- [ ] Extract person mentions and create `Person` entities

### 2.3 MCC Councillor Profiles
- [ ] Build `MccCouncillorScraper` extending `BaseScraper`
- [ ] Scrape current councillor profile pages
- [ ] Extract: name, ward, party, committee memberships, photo URL
- [ ] Create `Person` records with `jurisdiction = "local_melbourne"`
- [ ] Store source records with full citation

### 2.4 AEC Donation Data Import
- [ ] Download CSV zip from transparency.aec.gov.au/download
- [ ] Build importer for donation CSVs
- [ ] Parse and normalize donor names
- [ ] Create source records for each donation entry
- [ ] Run initial entity resolution against existing persons

### 2.5 Electorate Boundary Import
- [ ] Download AEC federal electorate shapefiles
- [ ] Download VEC state electorate boundaries from Data Vic
- [ ] Convert to GeoJSON using geopandas
- [ ] Load into PostGIS
- [ ] Build API endpoint: `GET /api/v1/electorates?lat=X&lon=Y` (who represents me?)

### 2.6 Basic Profile API
- [ ] Enhance profiles endpoint with source records
- [ ] Add endpoint: `GET /api/v1/profiles/{id}/sources` (all raw data for a person)
- [ ] Add endpoint: `GET /api/v1/profiles/{id}/relationships` (from Neo4j)
- [ ] Pagination, filtering, and sorting

---

## Phase 3: Relationship Graph (Weeks 3-4)

### 3.1 Neo4j Schema and Sync
- [ ] Define node types: Person, Organisation, Meeting, Division, Donation
- [ ] Define relationship types: ATTENDED, VOTED_IN, DONATED_TO, DIRECTOR_OF, MEMBER_OF
- [ ] Build PostgreSQL → Neo4j sync worker (Celery task)
- [ ] Verify graph queries work for basic relationship traversal

### 3.2 They Vote For You Integration
- [ ] Register for API key
- [ ] Build importer for Melbourne-area federal MPs
- [ ] Import all divisions (votes) those MPs participated in
- [ ] Create VOTED_IN relationships in Neo4j
- [ ] Build API endpoint for voting records

### 3.3 Entity Resolution v1
- [ ] Configure Splink with DuckDB backend
- [ ] Define comparison columns for person matching
- [ ] Run initial deduplication across MCC + AEC data
- [ ] Build review queue API endpoints
- [ ] Set auto-merge and human-review thresholds

---

## Phase 4: Frontend MVP (Weeks 5-8)

### 4.1 SvelteKit Setup
- [ ] Initialize SvelteKit project in `frontend/`
- [ ] Configure TypeScript, ESLint, Prettier
- [ ] Set up API client to communicate with FastAPI backend
- [ ] Basic layout with navigation

### 4.2 Landing Page — Map View
- [ ] Integrate MapLibre GL JS
- [ ] Load electorate boundaries as GeoJSON overlay
- [ ] Geolocation: "Who represents me?" feature
- [ ] Click electorate → see representatives

### 4.3 Profile Pages
- [ ] Person profile page with all known data
- [ ] Source citations for every data point
- [ ] Timeline of activities
- [ ] Related entities sidebar

### 4.4 Search
- [ ] Integrate Meilisearch
- [ ] Search across people, organisations, policies
- [ ] Faceted filtering (party, jurisdiction, entity type)
- [ ] Autocomplete/typeahead

---

## Phase 5: Victorian Parliament (Weeks 9-12)

### 5.1 Hansard Scraper
- [ ] Build Playwright-based scraper for hansard.parliament.vic.gov.au
- [ ] Parse speeches and attribute to members
- [ ] Extract division (vote) records
- [ ] Store in database with full citations

### 5.2 Register of Interests
- [ ] Download federal Register of Interests PDFs
- [ ] Build PDF parser for structured extraction
- [ ] Extract: shareholdings, directorships, property interests, gifts
- [ ] Cross-reference with ASIC data

### 5.3 ASIC Integration
- [ ] Apply for EDGE API access (do this ASAP — may take weeks)
- [ ] Build director cross-reference: politician → ASIC → company roles
- [ ] Visualize corporate networks in graph

---

## Key API Keys to Register (Do Now)

1. **They Vote For You**: Register at theyvoteforyou.org.au for API key
2. **OpenAustralia**: Register at openaustralia.org.au/api for API key
3. **ABN Lookup**: Register at abr.business.gov.au for GUID
4. **ASIC EDGE API**: Email webservices@asic.gov.au to begin application
5. **Meilisearch Cloud** (optional): Sign up at meilisearch.com if not self-hosting

---

## Infrastructure Priorities

1. **CI/CD Pipeline**: GitHub Actions for tests, linting, type checking on every PR
2. **Monitoring**: Basic health checks and error alerting
3. **Backup Strategy**: PostgreSQL daily backups from day one
4. **Security**: Environment variable management, no secrets in code, HTTPS everywhere
