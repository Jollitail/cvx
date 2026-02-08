# Tesseract - Melbourne Data Source Audit

## Overview

This document catalogs all identified public data sources for the Melbourne MVP, organized by institution. Each source includes access methods, data formats, update frequencies, and technical notes for scraping/integration.

---

## 1. Melbourne City Council (MCC)

### 1.1 Meeting Minutes & Agendas

| Field | Detail |
|---|---|
| **URL** | https://www.melbourne.vic.gov.au/about-council/committees-meetings/meeting-archive/Pages/meeting-archive.aspx |
| **Format** | HTML listing pages with links to PDF agendas and minutes |
| **Update Frequency** | After each meeting (Council meets ~twice monthly, Future Melbourne Committee meets regularly) |
| **Access Method** | Web scraping (HTML + PDF download) |
| **Authentication** | None required |
| **Rate Limiting** | Standard web server; respect robots.txt, use 2-3 second delays |
| **Notes** | Agendas published at 2pm Thursday before meetings. Archives available for meetings since at least 2020 (older via 'Archived' filter). Minutes typically in PDF format. |

**Data Extractable:**
- Meeting date, time, location
- Attendees (councillors present/absent)
- Agenda items and descriptions
- Voting records (if recorded in minutes)
- Public submissions received
- Resolutions and decisions

**Scraping Strategy:**
1. Crawl archive listing page for meeting links
2. For each meeting, download agenda PDF and minutes PDF
3. Extract text from PDFs using `pdfplumber` or `PyMuPDF`
4. Parse structured sections (attendees, agenda items, votes)
5. Store raw PDF + extracted text

### 1.2 Open Data Portal

| Field | Detail |
|---|---|
| **URL** | https://data.melbourne.vic.gov.au/ |
| **Format** | CSV, JSON, GeoJSON via REST API |
| **Update Frequency** | Varies by dataset (daily to annually) |
| **Access Method** | REST API (OpenDataSoft-powered) |
| **Authentication** | None for public datasets; API key for higher rate limits |
| **Rate Limiting** | Standard API rate limits |
| **Datasets Available** | 235+ datasets |

**Key Datasets:**
- Development activity (planning applications)
- Business establishment data (CLUE - Census of Land Use and Employment)
- Council financial data
- Infrastructure projects
- Property and building data
- Tree inventory and urban forest data

**API Endpoint:** `https://data.melbourne.vic.gov.au/api/explore/v2.1/`

**Scraping Strategy:**
1. Use REST API directly (no scraping needed)
2. Paginate through results using API parameters
3. Schedule periodic syncs for updated datasets

### 1.3 Councillor Profiles

| Field | Detail |
|---|---|
| **URL** | https://www.melbourne.vic.gov.au/about-council/councillors/ |
| **Format** | HTML pages |
| **Update Frequency** | After elections (every 4 years) and when details change |
| **Access Method** | Web scraping |
| **Authentication** | None |

**Data Extractable:**
- Name, title, ward/portfolio
- Photo URL
- Contact details (public office email/phone)
- Committee memberships
- Biography/background

### 1.4 Development Applications

| Field | Detail |
|---|---|
| **URL** | Various — check council planning portal |
| **Format** | Individual application pages, some PDFs |
| **Update Frequency** | As applications are lodged/decided |
| **Access Method** | Web scraping |
| **Notes** | May also appear in Open Data Portal. Check for planning register API. |

---

## 2. Victorian Parliament

### 2.1 Hansard (Parliamentary Debates)

| Field | Detail |
|---|---|
| **URL** | https://hansard.parliament.vic.gov.au/ |
| **Format** | HTML search interface; individual transcripts in HTML |
| **Update Frequency** | After each sitting day (Parliament sits ~50 days/year) |
| **Access Method** | Web scraping (no public API) |
| **Authentication** | None |
| **Rate Limiting** | Unknown — respect robots.txt, use conservative delays |

**Data Extractable:**
- Speaker name and party
- Speech text and topic
- Date and chamber (Legislative Assembly / Legislative Council)
- Division (vote) records — who voted Aye/No
- Questions without notice and answers
- Bills introduced and debated

**Critical Note:** Unlike the Federal Parliament (which has OpenAustralia API), the Victorian Parliament has **no public API** for Hansard. This means:
- Scraping the search interface at `hansard.parliament.vic.gov.au`
- Parsing HTML transcripts for structured data
- Extracting division (vote) tables when they appear in transcripts
- This is a significant engineering effort

**Scraping Strategy:**
1. Use Playwright (JS-rendered search interface likely)
2. Search by date range, chamber, and member
3. Parse transcript HTML for speeches and divisions
4. Extract member names, parties, vote positions from division tables
5. Store raw HTML + structured extractions

### 2.2 MP Profiles and Electorate Data

| Field | Detail |
|---|---|
| **URL** | https://www.parliament.vic.gov.au/members |
| **Format** | HTML pages |
| **Update Frequency** | After elections and changes |
| **Access Method** | Web scraping |

**Data Extractable:**
- Name, party, electorate
- Chamber (Assembly/Council)
- Committee memberships
- Contact details
- Photo

**Also see:** Parliament Electorate Maps at https://findelectorate.parliament.vic.gov.au/

### 2.3 Committee Reports

| Field | Detail |
|---|---|
| **URL** | https://www.parliament.vic.gov.au/get-involved/committees/ |
| **Format** | PDF reports, HTML summary pages |
| **Update Frequency** | As reports are tabled |
| **Access Method** | Web scraping + PDF download |

---

## 3. Australian Electoral Commission (AEC) — Federal Data

### 3.1 Political Donations (Transparency Register)

| Field | Detail |
|---|---|
| **URL** | https://transparency.aec.gov.au/ |
| **Download URL** | https://transparency.aec.gov.au/download |
| **Format** | CSV files in ZIP archives |
| **Update Frequency** | Annual returns published by first business day of February; election returns published 24 weeks after polling day |
| **Access Method** | Bulk CSV download |
| **Authentication** | None |

**Data Available:**
- **Annual returns**: Donations received by political parties, associated entities, third parties, and significant third parties
- **Election returns**: Election-specific financial information
- **Donor returns**: Individual donors who donated above the disclosure threshold
- Donor name, address, amount, date, recipient party/candidate

**Schema (CSV fields typically include):**
- Financial year
- Entity type (party, donor, associated entity, third party)
- Entity name
- Receipt type (donation, other receipt)
- Donor/payer name
- Amount
- Address details

**Integration Strategy:**
1. Download bulk ZIP from `/download` endpoint
2. Extract CSVs
3. Parse and normalize donor names (critical for entity resolution)
4. Match donors to entities in our database
5. Schedule annual sync after February publication

### 3.2 Federal Electorate Boundaries (GIS)

| Field | Detail |
|---|---|
| **URL** | https://www.aec.gov.au/electorates/gis/gis_datadownload.htm |
| **Format** | ESRI Shapefile (.shp), MID/MIF, MapInfo TAB |
| **Update Frequency** | After redistributions (every ~7 years) |
| **Access Method** | Direct file download |
| **Authentication** | None |

**Victorian-Specific Data:**
- Electoral boundaries for Victoria (October 2024 redistribution)
- 38 federal electoral divisions
- Available as ESRI shapefile and MapInfo formats

**Also Available:**
- GeoJSON format via GitHub: https://github.com/pmcau/AustralianElectorates
- Digital Atlas of Australia (March 2025): https://digital.atlas.gov.au/

**Integration Strategy:**
1. Download shapefiles from AEC
2. Convert to GeoJSON using `ogr2ogr` or `geopandas`
3. Load into PostGIS for spatial queries
4. Convert to vector tiles for MapLibre rendering

### 3.3 Federal Election Results

| Field | Detail |
|---|---|
| **URL** | https://results.aec.gov.au/ |
| **Format** | CSV downloads available |
| **Update Frequency** | After each election |
| **Access Method** | Direct download |

---

## 4. They Vote For You (Federal Voting Data)

| Field | Detail |
|---|---|
| **URL** | https://theyvoteforyou.org.au/ |
| **API Docs** | https://theyvoteforyou.org.au/help/data |
| **Format** | JSON REST API |
| **Scope** | **Federal Parliament only** (House of Representatives + Senate) |
| **Access Method** | REST API with API key |
| **Authentication** | Free API key required (register on site) |
| **Rate Limiting** | Not documented — use conservative request rates |
| **License** | Open data, free to reuse |

**API Endpoints:**
- `GET /api/v1/people.json` — List all current MPs/Senators
- `GET /api/v1/people/{id}.json` — Individual member details
- `GET /api/v1/divisions.json` — List divisions (votes), filterable by date/house
- `GET /api/v1/divisions/{id}.json` — Individual division details with vote breakdown
- `GET /api/v1/policies.json` — Policy positions and how members voted on them

**Data Available:**
- Member profiles (name, electorate, party)
- Division records (motion text, date, chamber)
- Vote breakdown per division (who voted Aye/No/Absent)
- Policy analysis (agreement/disagreement with policy positions)

**Limitations:**
- Federal Parliament only — NO Victorian state parliament data
- Division data from February 2006 onwards
- API returns max 100 results per request

**Integration Strategy:**
1. Register for API key
2. Bulk import all Melbourne-area federal MP profiles
3. Import all divisions those MPs participated in
4. Schedule periodic sync for new divisions
5. Cross-reference with AEC donation data

---

## 5. OpenAustralia (Federal Hansard)

| Field | Detail |
|---|---|
| **URL** | https://www.openaustralia.org.au/ |
| **API Docs** | https://www.openaustralia.org.au/api/ |
| **Format** | JSON/XML REST API |
| **Scope** | Federal Parliament Hansard |
| **Access Method** | REST API with API key |
| **Authentication** | Free API key required |

**API Endpoints:**
- `getRepresentatives` / `getSenators` — Member listings
- `getRepresentative` / `getSenator` — Individual member details
- `getDebates` — Parliamentary debates text
- `getHansard` — Full Hansard records
- `getDivisions` — Electoral division information

**Python Client:** `openaustralia` package available on PyPI

**Integration Strategy:**
1. Use for federal MP speech records and debate text
2. Supplement They Vote For You data with speech context
3. Cross-reference speakers with entity database

---

## 6. ASIC (Company & Director Data)

### 6.1 ASIC Connect (Free Search)

| Field | Detail |
|---|---|
| **URL** | https://asicconnect.asic.gov.au/public/ (or https://connectonline.asic.gov.au/) |
| **Format** | HTML search results |
| **Access Method** | Web interface (manual search) |
| **Authentication** | None for basic search |
| **Cost** | Free for basic company status; $9 for current extract; $20 for current+historical |

**Free Data:**
- Company name, ACN, ABN
- Company status (registered, deregistered)
- Company type
- Registration date/state

**Paid Data (per search):**
- Current and former directors/officeholders (names, appointment dates)
- Registered address
- Share structure and shareholders
- Document history

### 6.2 ASIC EDGE API (For Approved Service Providers)

| Field | Detail |
|---|---|
| **Access** | Apply via webservices@asic.gov.au |
| **Format** | API (RESTful) |
| **Authentication** | Approved Digital Service Provider status required |
| **Cost** | Free API access once approved |

**Data Available:**
- Company register data
- Business names register data
- Officeholder details (names, positions, dates)

**Recommendation:** Apply for ASIC EDGE API access early. The approval process may take weeks. In the meantime, use bulk data from third-party sources or manual lookups.

### 6.3 Third-Party Information Brokers

For bulk director/officer data without EDGE API approval:
- **InfoTrack**: ASIC-approved broker, per-search pricing
- **GlobalX (Dye & Durham)**: PDF reports, per-search pricing
- **Cost consideration**: At $9-20 per search, bulk lookups get expensive. Prioritize targeted searches for known politicians/donors.

**Integration Strategy:**
1. Apply for ASIC EDGE API access
2. While waiting, manually check key individuals via ASIC Connect
3. Once approved, build automated director cross-referencing
4. Cross-reference: politician names → ASIC director search → company connections

---

## 7. Victorian Electoral Commission (VEC)

### 7.1 State Electorate Boundaries (GIS)

| Field | Detail |
|---|---|
| **URL** | https://www.vec.vic.gov.au/electoral-boundaries/download-boundary-maps |
| **Alternative** | https://discover.data.vic.gov.au/dataset/vicmap-admin |
| **Format** | Shapefile, GeoJSON via Vicmap Admin dataset |
| **Update Frequency** | After redistributions (~every 8 years) |
| **Access Method** | Direct download |
| **Authentication** | None |

**Data Available:**
- Legislative Assembly (lower house) electoral district boundaries
- Legislative Council (upper house) electoral region boundaries
- Local government area (LGA) boundaries
- Postcode boundaries

**Also Available From:**
- Data.gov.au Geoscape Administrative Boundaries (CC BY 4.0 license)
- Electoral Boundaries Commission: https://www.ebc.vic.gov.au/

### 7.2 State Election Results

| Field | Detail |
|---|---|
| **URL** | https://www.vec.vic.gov.au/results |
| **Format** | HTML pages, some CSV |
| **Update Frequency** | After elections |

---

## 8. Land Victoria / LANDATA (Property Data)

| Field | Detail |
|---|---|
| **URL** | https://www.landata.online/ |
| **Operator** | SERV (Secure Electronic Registries Victoria) |
| **Format** | API (RESTful) and web interface |
| **Access Method** | Registration required; per-search fees apply |
| **Authentication** | Account registration required |

### Digital Distribution Platform (DDP) APIs

- **Discovery API**: Search parcels, properties, titles, and proprietor names
- **Orders API**: Order title searches and related products
- **Proprietor Search**: Search by owner name across all Victorian titles

### Costs
- Title search: ~$3-7 per search
- Property data reports: varies
- Bulk access: Enterprise pricing via SERV Retrieve/Verify products

### Relevance to Tesseract
- Can identify if politicians own investment properties
- Cross-reference politician addresses with property records
- Map development applications to property interests

### Practical Limitations
- Per-search fees make bulk scanning expensive
- Best used for targeted investigations (e.g., "Does Councillor X own property near this development approval?")
- Not viable for bulk scraping

**Integration Strategy:**
1. Register for LANDATA account
2. Build targeted search workflow (not bulk)
3. Trigger searches based on: development approvals near politician-linked properties
4. Store results with full audit trail of what was searched and why

---

## 9. Victorian Government Open Data

### 9.1 Data Victoria (data.vic.gov.au)

| Field | Detail |
|---|---|
| **URL** | https://www.data.vic.gov.au/ or https://discover.data.vic.gov.au/ |
| **Format** | Various (CSV, JSON, GeoJSON, API) |
| **Platform** | CKAN |
| **Access Method** | CKAN API + direct downloads |
| **Authentication** | None for public datasets |
| **Datasets** | 4,800+ from Victorian government departments |

**Relevant Datasets:**
- Victorian Electoral Commission boundaries and results
- Vicmap spatial data (addresses, admin boundaries)
- Government appointments
- Planning scheme data

### 9.2 Victorian Government Gazette

| Field | Detail |
|---|---|
| **URL** | http://www.gazette.vic.gov.au/ |
| **Format** | PDF |
| **Update Frequency** | Weekly (general); as needed (special) |
| **Content** | Government appointments, contracts, regulatory notices |
| **Access Method** | PDF download + text extraction |

---

## 10. Australian Parliament House (Federal)

### 10.1 Federal MP Profiles

| Field | Detail |
|---|---|
| **URL** | https://www.aph.gov.au/Senators_and_Members |
| **Format** | HTML pages |
| **Access Method** | Web scraping |

### 10.2 Federal Parliamentary Registers of Interest

| Field | Detail |
|---|---|
| **URL** | https://www.aph.gov.au/Parliamentary_Business/Committees/House/Register |
| **Format** | PDF documents |
| **Update Frequency** | Updated as interests change |
| **Content** | Shareholdings, property, directorships, gifts, travel sponsored by others |

**This is gold for Tesseract** — official declaration of financial interests.

---

## 11. ABN Lookup (Australian Business Register)

| Field | Detail |
|---|---|
| **URL** | https://abr.business.gov.au/ |
| **API** | https://abr.business.gov.au/Tools/AbnLookup |
| **Format** | XML web service |
| **Access Method** | Free API with GUID registration |
| **Authentication** | Free registration for API GUID |

**Data Available:**
- ABN, ACN, entity name
- Business type
- GST registration status
- Main business location (state)
- Trading names

**Integration Strategy:**
- Cross-reference business names from donation records
- Verify entity details
- Link ABNs to ASIC company data

---

## Data Source Priority Matrix

For Melbourne MVP, prioritize data sources by impact and feasibility:

| Priority | Source | Impact | Difficulty | First Action |
|---|---|---|---|---|
| **P0** | MCC Meeting Minutes | High | Medium | Build Playwright scraper |
| **P0** | MCC Councillor Profiles | High | Low | Scrape profile pages |
| **P0** | AEC Donations (CSV) | High | Low | Download and parse CSVs |
| **P0** | AEC Electorate Boundaries | High | Low | Download shapefiles |
| **P1** | They Vote For You API | High | Low | Register API key, import |
| **P1** | OpenAustralia API | Medium | Low | Register API key, import |
| **P1** | VEC State Boundaries | High | Low | Download from Data Vic |
| **P1** | Federal Register of Interests | High | Medium | Download PDFs, extract |
| **P2** | Victorian Hansard | High | **High** | Build Playwright scraper |
| **P2** | ASIC Director Data | High | Medium | Apply for EDGE API |
| **P2** | ABN Lookup | Medium | Low | Register for API GUID |
| **P2** | MCC Open Data Portal | Medium | Low | Use REST API |
| **P3** | LANDATA Property | Medium | Medium | Register account |
| **P3** | Victorian Gazette | Low | Medium | PDF parsing pipeline |
| **P3** | Committee Reports | Medium | Medium | PDF download + extraction |
