# Tesseract - Entity Resolution Strategy

## The Problem

The same person appears differently across data sources:

- **Council minutes**: "Cr. Jane Smith"
- **AEC donations**: "Jane A. Smith, 123 Collins St Melbourne VIC 3000"
- **ASIC register**: "JANE ALICE SMITH, Director, ABC Holdings Pty Ltd"
- **They Vote For You**: "Jane Smith, MP for Melbourne"
- **Hansard**: "The Member for Melbourne, Ms Smith"

We need to reliably identify that these are all the same person, while distinguishing from "Jane Smith" the donor who is a completely different individual.

---

## Recommended Tool: Splink

### Why Splink?

- **Unsupervised**: No labeled training data required — critical when starting from scratch.
- **Scalable**: Handles millions of records (far beyond our MVP needs).
- **Probabilistic**: Produces confidence scores, not just yes/no matches.
- **Government-proven**: Used by UK NHS, Ministry of Defence, and other government agencies.
- **Active development**: Won Civil Service Awards 2025, actively maintained.
- **SQL backends**: Works with DuckDB (local) and PostgreSQL (production).
- **Visualizations**: Built-in tools to understand match quality.

### Why Not Dedupe?

- Requires labeled training pairs (manual effort to bootstrap).
- Struggles beyond ~2M records.
- Less actively maintained in 2025.
- Splink's unsupervised approach is better suited to our bootstrapping phase.

---

## Entity Resolution Pipeline

### Stage 1: Data Ingestion

```
[MCC Scraper] → [Raw Records Table]
[AEC CSV]     → [Raw Records Table]
[ASIC Data]   → [Raw Records Table]
[TVFY API]    → [Raw Records Table]
```

Each raw record stored with:
- `source_id`: Identifier within source system
- `source_type`: Which data source (mcc, aec, asic, tvfy, etc.)
- `raw_data`: Original data as JSONB
- `ingested_at`: Timestamp

### Stage 2: Normalization

Transform raw data into a standardized comparison format:

```python
# Input (raw from AEC)
{
    "name": "SMITH, Jane Alice",
    "address": "123 Collins St MELBOURNE VIC 3000",
    "entity_type": "Individual"
}

# Output (normalized)
{
    "given_name": "jane",
    "middle_name": "alice",
    "family_name": "smith",
    "full_name_normalized": "jane alice smith",
    "street_address": "123 collins st",
    "suburb": "melbourne",
    "state": "vic",
    "postcode": "3000",
    "entity_type": "person"
}
```

**Normalization Rules:**
1. **Names**: Lowercase, strip titles (Cr., Dr., Hon., MP, MLA, MLC), split into given/middle/family.
2. **Addresses**: Lowercase, standardize abbreviations (St→street, Rd→road), parse into components.
3. **Dates**: ISO 8601 format where available.
4. **Organizations**: Strip suffixes (Pty Ltd, Inc, Ltd), lowercase, trim whitespace.

**Python Libraries:**
- `nameparser`: Parse human names into components
- `pypostal` / `postal`: Parse and normalize addresses (uses libpostal)
- `python-dateutil`: Date parsing
- `unidecode`: Handle accented characters

### Stage 3: Blocking

Blocking reduces the comparison space. Instead of comparing every record to every other record (O(n²)), we only compare records that share a "blocking key."

**Blocking Strategies for Person Entities:**

| Block Key | Example | Purpose |
|---|---|---|
| First 3 chars of surname + first initial | `smi_j` | Primary block — catches most matches |
| Soundex of surname + first initial | `S530_j` | Catches spelling variations |
| Postcode | `3000` | Geographic clustering |
| Exact full name | `jane smith` | Quick exact match pass |

**Blocking Strategies for Organization Entities:**

| Block Key | Example | Purpose |
|---|---|---|
| First 4 chars of normalized name | `abc_` | Primary block |
| ABN/ACN | `12345678901` | Exact identifier match |

**Splink Implementation:**
```python
import splink.duckdb.blocking_rule_library as brl

blocking_rules = [
    brl.exact_match("full_name_normalized"),
    brl.exact_match("family_name"),
    "l.family_name = r.family_name AND substr(l.given_name, 1, 1) = substr(r.given_name, 1, 1)",
    "l.postcode = r.postcode AND l.family_name = r.family_name",
]
```

### Stage 4: Matching (Splink Comparison)

Define comparison columns and how to measure similarity:

```python
import splink.duckdb.comparison_library as cl
import splink.duckdb.comparison_template_library as ctl

settings = {
    "link_type": "dedupe_only",  # or "link_and_dedupe" for cross-source
    "comparisons": [
        ctl.name_comparison("given_name"),
        ctl.name_comparison("family_name"),
        cl.exact_match("middle_name", term_frequency_adjustments=True),
        ctl.date_comparison("date_of_birth", cast_strings_to_date=True),
        cl.exact_match("postcode"),
        ctl.name_comparison("suburb"),
        cl.exact_match("source_entity_id"),  # Same person in same source
    ],
    "blocking_rules_to_generate_predictions": blocking_rules,
    "retain_matching_columns": True,
    "retain_intermediate_calculation_columns": True,
}
```

**Comparison Levels (for name fields):**
1. **Exact match**: "jane" == "jane" → high weight
2. **Jaro-Winkler > 0.92**: "jane" vs "jayne" → medium-high weight
3. **Jaro-Winkler > 0.88**: "jane" vs "jan" → medium weight
4. **All other**: low weight

**Key Splink Features Used:**
- **Term frequency adjustments**: "Jane Smith" is a more common name than "Xerxes Zhivago" — matches on rare names carry more weight.
- **Expectation Maximization**: Splink estimates match weights from the data itself without labeled examples.
- **Match probability**: Each pair gets a probability score (0.0 to 1.0).

### Stage 5: Decision Thresholds

| Match Probability | Action | Volume (est.) |
|---|---|---|
| ≥ 0.95 | **Auto-merge**: Automatically link as same entity | ~70% of true matches |
| 0.70 – 0.95 | **Human review**: Flag for manual verification | ~20% of true matches |
| < 0.70 | **No match**: Treat as separate entities | Most non-matches |

These thresholds will be calibrated using Splink's built-in visualization tools:
- **Match weight histogram**: See distribution of match/non-match scores
- **Comparison viewer**: Inspect individual record pairs and their scores
- **Precision-recall**: Tune thresholds based on acceptable error rates

### Stage 6: Human Review Workflow

For records in the 0.70–0.95 range:

1. **Review Queue**: Web interface showing candidate pairs side by side
2. **Display**: All available attributes from both records, highlighted differences
3. **Actions**: Merge / Not Same / Defer
4. **Feedback Loop**: Human decisions feed back into Splink model for future improvement
5. **Audit Log**: Every merge/split decision recorded with reviewer, timestamp, reason

**Review Interface (API endpoints):**
```
GET  /api/v1/review/pending          — List pending review pairs
GET  /api/v1/review/{pair_id}        — Get pair details
POST /api/v1/review/{pair_id}/merge  — Confirm merge
POST /api/v1/review/{pair_id}/reject — Confirm not same
```

### Stage 7: Audit Trail

Every entity resolution decision is logged:

```sql
CREATE TABLE entity_resolution_log (
    id              BIGSERIAL PRIMARY KEY,
    entity_a_id     BIGINT NOT NULL,
    entity_b_id     BIGINT NOT NULL,
    action          VARCHAR(20) NOT NULL,  -- 'auto_merge', 'manual_merge', 'manual_reject', 'auto_reject'
    match_score     FLOAT,
    decided_by      VARCHAR(100),          -- 'system' or reviewer username
    decided_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reason          TEXT,
    splink_details  JSONB                  -- Full comparison details for transparency
);
```

---

## Handling Common Names

The "John Smith problem" — multiple real people with the same name.

### Disambiguation Attributes (ranked by usefulness)

1. **Role + institution**: "Cr. John Smith, City of Melbourne" vs "John Smith, donor"
2. **Address/postcode**: Different postcodes strongly suggest different people
3. **Date of birth**: When available (rare in public data)
4. **Middle name/initial**: Distinguishes "John A. Smith" from "John B. Smith"
5. **Temporal co-occurrence**: Can the same person be at two meetings simultaneously?
6. **Associated entities**: Different company affiliations suggest different people

### Strategy for Common Names

1. **Conservative matching**: For common names, require additional attribute matches (address, role, etc.)
2. **Source-specific identifiers**: If a source has unique IDs, use them as strong signals
3. **Cluster review**: When multiple "John Smith" records exist, present the full cluster for human review
4. **Entity profiles**: Once a person is confirmed, their profile accumulates attributes that help future matching

---

## Database Schema for Entity Resolution

### Core Tables

```sql
-- Canonical entity (the "resolved" identity)
CREATE TABLE entities (
    id              BIGSERIAL PRIMARY KEY,
    entity_type     VARCHAR(20) NOT NULL,  -- 'person', 'organization'
    canonical_name  VARCHAR(500) NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    confidence      FLOAT DEFAULT 1.0,
    metadata        JSONB DEFAULT '{}'
);

-- Raw records from each data source, linked to canonical entity
CREATE TABLE source_records (
    id              BIGSERIAL PRIMARY KEY,
    entity_id       BIGINT REFERENCES entities(id),
    source_type     VARCHAR(50) NOT NULL,   -- 'mcc', 'aec', 'asic', etc.
    source_id       VARCHAR(200),           -- ID within source system
    source_url      TEXT,
    raw_data        JSONB NOT NULL,
    normalized_data JSONB NOT NULL,
    ingested_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_updated  TIMESTAMPTZ
);

-- Entity aliases (all known names for an entity)
CREATE TABLE entity_aliases (
    id              BIGSERIAL PRIMARY KEY,
    entity_id       BIGINT REFERENCES entities(id) NOT NULL,
    alias_name      VARCHAR(500) NOT NULL,
    alias_type      VARCHAR(50),            -- 'formal', 'title', 'abbreviation'
    source_type     VARCHAR(50),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### Indexes

```sql
CREATE INDEX idx_source_records_entity ON source_records(entity_id);
CREATE INDEX idx_source_records_source ON source_records(source_type, source_id);
CREATE INDEX idx_entity_aliases_name ON entity_aliases(alias_name);
CREATE INDEX idx_entities_type ON entities(entity_type);
```

---

## Implementation Phases

### Phase 1: Basic Matching (MVP)
- Exact name matching across sources
- Simple normalization (lowercase, strip titles)
- All matches flagged for human review
- Manual merge via admin interface

### Phase 2: Probabilistic Matching
- Integrate Splink with DuckDB backend
- Configure comparison columns and blocking rules
- Auto-merge high-confidence matches
- Calibrate thresholds with initial data

### Phase 3: Continuous Resolution
- New records automatically compared against existing entities
- Webhook notifications for new potential matches
- Dashboard showing entity resolution statistics
- Splink model retrained periodically with human review feedback

### Phase 4: Advanced Features
- Cross-source relationship inference (person X appears in donation records AND company filings)
- Temporal analysis (track entity changes over time)
- Network-based disambiguation (use relationship graph to help resolve entities)

---

## Dependencies

```
splink>=3.9
duckdb>=0.9
nameparser>=1.1
python-dateutil>=2.8
unidecode>=1.3
```

Note: `pypostal` (libpostal wrapper) requires system-level installation of libpostal. Consider using a simpler address parser initially and adding libpostal later.
