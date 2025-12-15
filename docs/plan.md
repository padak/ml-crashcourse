# Event Research Application - Implementation Plan

> **Revision 2** - Updated based on second opinion review (OpenAI Codex GPT-5.1)

## 1. Executive Summary

### What We're Building
We're creating a web application called **Event Scout** for automated research of B2B conferences and summits. The application will allow users to enter criteria (topic, region, timeframe, target persona, sponsor) and automatically perform internet research using AI, then display a structured overview of discovered events.

### Why We're Building It
**Problem:** Manual searching for relevant B2B events is time-consuming. There is no unified tool that combines:
- Filtering by business persona (CFO, CTO, developer)
- Searching by sponsor/vendor (Anaplan, Fivetran, Palantir)
- Flexible date input using natural language ("next spring", "February 2025")
- Automatic aggregation from multiple sources

**Opportunity:** Existing platforms (10times, Eventbrite) are focused on *hosting* events or on the B2C segment. Our application will fill the gap for B2B discovery with AI-powered search.

### Who We're Building It For
**Primary User:** Sales/Marketing professional who needs to:
- Identify conferences where their target audience gathers
- Find events sponsored by competitors or potential partners
- Plan event attendance in a specific region and time period

### Success Criteria
| Criterion | Metric |
|-----------|--------|
| Functionality | Application can find and display events based on given criteria |
| Data Quality | Found events contain: name, location, date, URL, description, and sponsors when available |
| Usability | User receives relevant results within 60 seconds |
| Modularity | Search provider (Perplexity) is easily replaceable |

---

## 2. Technical Solution

### System Architecture

```
+------------------+     +------------------+     +------------------+
|                  |     |                  |     |                  |
|   React Frontend |<--->|   FastAPI        |<--->|   Search Module  |
|   (SPA)          |     |   Backend        |     |   (Perplexity)   |
|                  |     |                  |     |                  |
+------------------+     +--------+---------+     +------------------+
        ^                         |
        |                         v
        |                +------------------+
        |                |                  |
        +---- SSE -------|   SQLite DB      |
         (progress)      |   (events.db)    |
                         |                  |
                         +------------------+
```

### Frontend (React)

**Components:**
1. **SearchForm** - Form for entering search criteria
   - Topic/Category input (text + autocomplete from category list)
   - Region input (text with hints: "US", "Florida", "Prague")
   - Date range (combination of date-picker and free text for "next spring")
   - Persona selector (multi-select: CFO, CTO, Developer, CMO...)
   - Sponsor input (text for vendor name)

2. **SearchProgress** - Search progress visualization
   - Progress bar with percentage status
   - **SSE streaming** for real-time updates from backend
   - Display of current step (generating queries, searching, extracting...)

3. **EventsTable** - Results table
   - Columns: Name, Date, Location, Category, Actions
   - Table filtering and sorting
   - Pagination

4. **EventDetail** - Detailed event view (modal or new page)
   - All discovered information
   - Link to source page
   - List of sponsors (if found)

**Technologies:** React 18, TypeScript, Tailwind CSS, React Query for data fetching

### Backend (FastAPI)

**API Endpoints:**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/search` | POST | Start new event research (returns search_id) |
| `/api/search/{id}/status` | GET | Status of ongoing search |
| `/api/search/{id}/stream` | GET | **SSE endpoint** for real-time progress |
| `/api/events` | GET | List of all stored events (with pagination) |
| `/api/events/{id}` | GET | Detail of specific event |
| `/api/events/{id}` | DELETE | Delete event |
| `/api/health` | GET | Health check |

**Data Models:**

**SearchRequest:**
- topic: string (topic/category)
- region: string (geographic area)
- date_query: string (free text or ISO date range)
- personas: list[string] (target personas)
- sponsor: string | null (searched sponsor)

**SearchStatus:**
- id: UUID
- status: enum (queued, running, completed, failed)
- progress: int (0-100)
- current_step: string (description of current step)
- events_found: int
- error_message: string | null
- created_at: datetime
- completed_at: datetime | null

**Event:**
- id: UUID
- name: string
- description: string
- location: string (city, state)
- start_date: date | null
- end_date: date | null
- date_source: string (original text before parsing)
- url: string (official page)
- category: string
- target_personas: list[string]
- sponsors: list[string]
- source_urls: list[string] (where we found the info)
- confidence_score: float (0-1, how confident we are in the data)
- raw_data: dict (original data from Perplexity)
- created_at: datetime
- search_id: UUID (which search it belongs to)

### Background Processing (FastAPI BackgroundTasks + SSE)

**Async Processing Architecture:**
```
POST /api/search
    |
    v
[Input Validation] --> [Save SearchStatus to DB] --> [Return search_id]
    |
    v
[BackgroundTask started]
    |
    +---> [Query Builder] ---> [Perplexity Queries] ---> [Extraction] ---> [Save]
    |           |                      |                     |              |
    v           v                      v                     v              v
[SSE: 10%]  [SSE: 30%]           [SSE: 60%]            [SSE: 90%]    [SSE: 100%]
```

**SSE Event format:**
```json
{
  "type": "progress",
  "data": {
    "progress": 45,
    "step": "Searching: 'banking conferences Florida 2025'",
    "events_found": 3
  }
}
```

### Search Module (Modular Design)

**Abstraction:**
```
SearchProvider (interface)
    |
    +-- PerplexityProvider (implementation)
    +-- [FutureProvider] (prepared for extension)
```

**PerplexityProvider:**
- Uses Perplexity Sonar Pro API
- Multi-query strategy: sends 3-5 variant queries in parallel
- Structured outputs: extracts data into JSON schema
- Rate limiting: respects 50 req/min limit
- Caching: stores results for repeated queries

**Rate Limit Guardrails:**
- MAX_QUERIES_PER_SEARCH = 5 (limit on queries per search)
- MAX_SEARCHES_PER_MINUTE = 10 (application-level throttling)
- Retry with exponential backoff on 429 errors
- Graceful degradation: returns partial results when limit is reached

**Search Strategy:**
1. Convert user inputs to optimized queries
   - "banking industry, CFO, Florida, Q1 2025" ->
   - ["banking conferences Florida January 2025", "finance summit CFO Florida spring 2025", "financial services events Florida Q1 2025"]

2. Parallel query execution (up to 5 queries)

3. Result aggregation and deduplication
   - Fuzzy matching on event names (Levenshtein distance)
   - Merging information from multiple sources
   - Stable dedupe keys: name + location + start_date

4. Structured extraction (JSON schema for Event model)

### Date Parsing (Natural Language)

**Library:** `dateparser` with multi-language support configuration

**Supported Formats:**
- ISO dates: "2025-03-15", "March 2025"
- Relative: "next month", "in 3 weeks", "next spring"
- Quarters: "Q1 2025", "first quarter"
- Seasons: "in spring", "summer 2025", "fall 2025"
- Ranges: "February to March", "January-March 2025"

**Implementation:**
```
Input: "spring 2025"
    |
    v
[dateparser.parse()] --> {start: "2025-03-01", end: "2025-05-31"}
    |
    v
[Save original as date_source for audit]
```

**Configuration:**
- PREFER_DATES_FROM = "future" (prefer future dates)
- TIMEZONE = "UTC" (normalize to UTC, display in locale)
- Fallback: if parsing fails, use raw text in query

### Data Storage (SQLite)

**Database:** SQLite (simple, ACID, no installation required, easy migration)

**Schema:**
```sql
CREATE TABLE searches (
    id TEXT PRIMARY KEY,
    topic TEXT,
    region TEXT,
    date_query TEXT,
    date_start DATE,
    date_end DATE,
    personas TEXT,  -- JSON array
    sponsor TEXT,
    status TEXT DEFAULT 'queued',
    progress INTEGER DEFAULT 0,
    current_step TEXT,
    events_found INTEGER DEFAULT 0,
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE TABLE events (
    id TEXT PRIMARY KEY,
    search_id TEXT REFERENCES searches(id),
    name TEXT NOT NULL,
    description TEXT,
    location TEXT,
    start_date DATE,
    end_date DATE,
    date_source TEXT,
    url TEXT,
    category TEXT,
    target_personas TEXT,  -- JSON array
    sponsors TEXT,  -- JSON array
    source_urls TEXT,  -- JSON array
    confidence_score REAL,
    raw_data TEXT,  -- JSON
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_events_search_id ON events(search_id);
CREATE INDEX idx_events_start_date ON events(start_date);
CREATE INDEX idx_searches_status ON searches(status);
```

**Advantages over JSON:**
- ACID transactions (no race conditions)
- Indexes for fast queries
- Native pagination (LIMIT/OFFSET)
- Easy migration to PostgreSQL/DuckDB in the future

**Indexing for Future Embeddings:**
- Each event has a `raw_data` field with original text
- Prepared for future vector embeddings (ChromaDB, FAISS)
- Ability to add embedding column (BLOB) without schema changes

### Observability

**Structured Logging:**
```python
{
    "timestamp": "2025-01-15T10:30:00Z",
    "level": "INFO",
    "request_id": "abc-123",
    "search_id": "def-456",
    "event": "search_started",
    "data": {
        "topic": "banking",
        "region": "Florida",
        "queries_count": 3
    }
}
```

**Request ID Tracking:**
- Each request gets a unique `X-Request-ID` header
- Request ID propagates to all logs and SSE messages
- Frontend can use for debugging

**Metrics (logged, not exported):**
- search_duration_seconds
- events_found_count
- perplexity_api_calls_count
- perplexity_api_errors_count

**Error Handling:**
- All exceptions logged with request_id and stack trace
- User-friendly error messages in API responses
- Graceful degradation on API failures

### Configuration and Environment

**Environment variables:**
- `PERPLEXITY_API_KEY` - API key for Perplexity
- `DATABASE_URL` - path to SQLite database (default: ./data/events.db)
- `LOG_LEVEL` - logging level (default: INFO)
- `LOG_FORMAT` - json or text (default: json)
- `MAX_QUERIES_PER_SEARCH` - max queries per search (default: 5)
- `CORS_ORIGINS` - allowed CORS origins (default: http://localhost:3000)

### Security (Single-User)

**CORS Configuration:**
- Explicit whitelist of allowed origins
- Credentials: false (no cookies)
- Methods: GET, POST, DELETE

**Input Validation:**
- Pydantic models for all inputs
- Max string length (DoS prevention)
- Sanitization before DB storage

---

## 3. Work Plan by Phases

### Phase 1: Project Foundation ✅ COMPLETED
**Goal:** Functional application skeleton

**Tasks:**
- [x] Initialize project (FastAPI backend, React frontend)
- [x] Set up project structure and virtual environment
- [x] SQLite database setup + schema
- [x] Basic FastAPI application with health-check endpoint
- [x] CORS configuration
- [x] Structured logging setup
- [x] Basic React application with routing

**Outcome:** Application starts, frontend communicates with backend, DB is ready

**Completed:** 2024-12-15

---

### Phase 2: Search Module and Perplexity Integration
**Goal:** Functional search via Perplexity API

**Tasks:**
- [ ] Abstract SearchProvider interface
- [ ] PerplexityProvider implementation
- [ ] Query builder (convert user inputs to search queries)
- [ ] Date parser integration (dateparser library)
- [ ] Structured event extraction from Perplexity responses
- [ ] Rate limit guardrails
- [ ] Unit tests for search module

**Outcome:** Module can find events based on given criteria

---

### Phase 3: API Endpoints, Storage, and Background Processing
**Goal:** Complete backend API with async processing

**Tasks:**
- [ ] SQLite repository implementation (CRUD operations)
- [ ] Search endpoint (POST /api/search) with BackgroundTasks
- [ ] SSE endpoint for progress streaming
- [ ] Events endpoints (GET, DELETE) with pagination
- [ ] Search status tracking
- [ ] Request ID middleware
- [ ] Error handling and input validation

**Outcome:** API is complete and testable via Swagger UI

---

### Phase 4: Frontend - Search Form
**Goal:** User interface for entering criteria

**Tasks:**
- [ ] SearchForm component
- [ ] Topic/category input with autocomplete
- [ ] Region input with hints
- [ ] Date picker + free text input
- [ ] Multi-select for personas
- [ ] Sponsor input
- [ ] Form validation

**Outcome:** User can enter all search criteria

---

### Phase 5: Frontend - Results and Detail
**Goal:** Display and browse found events

**Tasks:**
- [ ] SearchProgress component with SSE connection
- [ ] EventsTable component with filters and sorting
- [ ] EventDetail modal/page
- [ ] Pagination
- [ ] Export results (CSV)

**Outcome:** Complete user flow from input to browsing results

---

### Phase 6: Finalization and Polish
**Goal:** Production-ready application

**Tasks:**
- [ ] Error states and empty states in UI
- [ ] Loading skeletons
- [ ] Responsive design
- [ ] README with running instructions
- [ ] End-to-end testing

**Outcome:** Application is stable, usable, and documented

---

## Risks and Mitigation

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Perplexity API rate limits | Medium | Medium | Rate limit guardrails, exponential backoff, graceful degradation |
| Poor/incomplete search data | High | Medium | Multi-query strategy, result validation, confidence scoring |
| Unstable structured data extraction | Medium | High | Fallback to free text, schema validation |
| Date parsing failures | Medium | Low | Fallback to raw text, preserve original input |
| SQLite performance with large data | Low | Medium | Indexes, pagination, migration path to PostgreSQL |

---

## Technical Specification

### Required Dependencies

**Backend (Python):**
- fastapi
- uvicorn
- pydantic
- httpx (for Perplexity API)
- python-dotenv
- aiosqlite (async SQLite)
- dateparser (natural language dates)
- sse-starlette (Server-Sent Events)
- python-json-logger (structured logging)

**Frontend (Node.js):**
- react
- typescript
- tailwindcss
- @tanstack/react-query
- react-router-dom

### Directory Structure

```
event-scout/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── routes/
│   │   │   │   ├── search.py
│   │   │   │   ├── events.py
│   │   │   │   └── health.py
│   │   │   ├── deps.py
│   │   │   └── middleware.py
│   │   ├── core/
│   │   │   ├── config.py
│   │   │   └── logging.py
│   │   ├── db/
│   │   │   ├── database.py
│   │   │   ├── models.py
│   │   │   └── repository.py
│   │   ├── models/
│   │   │   ├── event.py
│   │   │   └── search.py
│   │   ├── services/
│   │   │   ├── search/
│   │   │   │   ├── base.py
│   │   │   │   ├── perplexity.py
│   │   │   │   └── query_builder.py
│   │   │   ├── date_parser.py
│   │   │   └── event_processor.py
│   │   └── utils/
│   ├── tests/
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── SearchForm/
│   │   │   ├── SearchProgress/
│   │   │   ├── EventsTable/
│   │   │   └── EventDetail/
│   │   ├── pages/
│   │   ├── hooks/
│   │   │   └── useSearchStream.ts
│   │   ├── api/
│   │   └── types/
│   ├── package.json
│   └── tailwind.config.js
├── data/
│   └── events.db
└── README.md
```
