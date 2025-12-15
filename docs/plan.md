# Event Research Application - Implementation Plan

> **Revision 2** - Updated based on second opinion review (OpenAI Codex GPT-5.1)

## 1. Manager's Summary

### Co jdeme delat
Vytvarime webovou aplikaci **Event Scout** pro automatizovany research B2B konferenci a summitu. Aplikace umozni uzivateli zadat kriteria (tema, region, termin, cilova persona, sponzor) a automaticky provede vyzkum na internetu pomoci AI, nasledne zobrazi strukturovany prehled nalezenych eventu.

### Proc to jdeme delat
**Problem:** Manualni hledani relevantnich B2B eventu je casove narocne. Neexistuje jednotny nastroj, ktery by kombinoval:
- Filtrovani podle business persony (CFO, CTO, developer)
- Hledani podle sponzoru/vendoru (Anaplan, Fivetran, Palantir)
- Flexibilni zadavani terminu prirozenym jazykem ("na jare", "unor 2025")
- Automatickou agregaci z vice zdroju

**Prilezitost:** Existujici platformy (10times, Eventbrite) jsou zamereny na *poradani* eventu nebo na B2C segment. Nase aplikace vyplni mezeru pro B2B discovery s AI-powered searchem.

### Pro koho to delame
**Primarni uzivatel:** Sales/Marketing profesional, ktery potrebuje:
- Identifikovat konference kde se schousi jeho cilova skupina
- Najit eventy sponzorovane konkurenci nebo potencialnimi partnery
- Planovat ucast na eventech v konkretnim regionu a obdobi

### Jak se pozna uspech
| Kriterium | Metrika |
|-----------|---------|
| Funkcnost | Aplikace dokaze najit a zobrazit eventy na zaklade zadanych kriterii |
| Kvalita dat | Nalezene eventy obsahuji: nazev, misto, datum, URL, popis, a pokud mozno sponzory |
| Pouzitelnost | Uzivatel ziska relevantni vysledky do 60 sekund |
| Modularita | Search provider (Perplexity) je snadno nahraditelny |

---

## 2. Technicke Reseni

### Architektura systemu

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

**Komponenty:**
1. **SearchForm** - Formular pro zadani kriterii vyhledavani
   - Topic/Category input (text + autocomplete ze seznamu kategorii)
   - Region input (text s napovedy: "US", "Florida", "Praha")
   - Date range (kombinace date-pickeru a volneho textu pro "pristi rok na jare")
   - Persona selector (multi-select: CFO, CTO, Developer, CMO...)
   - Sponsor input (text pro nazev vendora)

2. **SearchProgress** - Vizualizace prubehu vyhledavani
   - Progress bar s procentualnim stavem
   - **SSE streaming** pro real-time updaty z backendu
   - Zobrazeni aktualniho kroku (generovani queries, vyhledavani, extrakce...)

3. **EventsTable** - Tabulka s vysledky
   - Sloupce: Nazev, Datum, Misto, Kategorie, Akce
   - Filtrovani a razeni v tabulce
   - Pagination

4. **EventDetail** - Detailni pohled na event (modal nebo nova stranka)
   - Vsechny zjistene informace
   - Odkaz na zdrojovou stranku
   - Seznam sponzoru (pokud nalezeno)

**Technologie:** React 18, TypeScript, Tailwind CSS, React Query pro data fetching

### Backend (FastAPI)

**API Endpoints:**

| Endpoint | Metoda | Popis |
|----------|--------|-------|
| `/api/search` | POST | Spusti novy event research (vraci search_id) |
| `/api/search/{id}/status` | GET | Stav probihajiciho searche |
| `/api/search/{id}/stream` | GET | **SSE endpoint** pro real-time progress |
| `/api/events` | GET | Seznam vsech ulozenych eventu (s paginaci) |
| `/api/events/{id}` | GET | Detail konkretniho eventu |
| `/api/events/{id}` | DELETE | Smazani eventu |
| `/api/health` | GET | Health check |

**Datove modely:**

**SearchRequest:**
- topic: string (tema/kategorie)
- region: string (geograficka oblast)
- date_query: string (volny text nebo ISO date range)
- personas: list[string] (cilove persony)
- sponsor: string | null (hledany sponzor)

**SearchStatus:**
- id: UUID
- status: enum (queued, running, completed, failed)
- progress: int (0-100)
- current_step: string (popis aktualniho kroku)
- events_found: int
- error_message: string | null
- created_at: datetime
- completed_at: datetime | null

**Event:**
- id: UUID
- name: string
- description: string
- location: string (mesto, stat)
- start_date: date | null
- end_date: date | null
- date_source: string (puvodni text pred parsovanim)
- url: string (oficialni stranka)
- category: string
- target_personas: list[string]
- sponsors: list[string]
- source_urls: list[string] (kde jsme info nasli)
- confidence_score: float (0-1, jak si jsme jisti daty)
- raw_data: dict (puvodni data z Perplexity)
- created_at: datetime
- search_id: UUID (ke kteremu searchi patri)

### Background Processing (FastAPI BackgroundTasks + SSE)

**Architektura async zpracovani:**
```
POST /api/search
    |
    v
[Validace inputu] --> [Ulozeni SearchStatus do DB] --> [Return search_id]
    |
    v
[BackgroundTask spusten]
    |
    +---> [Query Builder] ---> [Perplexity Queries] ---> [Extrakce] ---> [Ulozeni]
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
    "step": "Vyhledavam: 'banking conferences Florida 2025'",
    "events_found": 3
  }
}
```

### Search Module (Modularni design)

**Abstrakce:**
```
SearchProvider (interface)
    |
    +-- PerplexityProvider (implementace)
    +-- [BudoucnostProvider] (pripraveno pro rozsireni)
```

**PerplexityProvider:**
- Pouziva Perplexity Sonar Pro API
- Multi-query strategie: posila 3-5 variantnich dotazu paralelne
- Strukturovane vystupy: extrahuje data do JSON schematu
- Rate limiting: respektuje 50 req/min limit
- Caching: uklada vysledky pro opakovane dotazy

**Rate Limit Guardrails:**
- MAX_QUERIES_PER_SEARCH = 5 (omezeni poctu queries na jedno vyhledavani)
- MAX_SEARCHES_PER_MINUTE = 10 (throttling na urovni aplikace)
- Retry s exponential backoff pri 429 errors
- Graceful degradation: pri dosazeni limitu vraci castecne vysledky

**Search strategie:**
1. Prevod uzivatelskych vstup na optimalizovane queries
   - "banking industry, CFO, Florida, Q1 2025" ->
   - ["banking conferences Florida January 2025", "finance summit CFO Florida spring 2025", "financial services events Florida Q1 2025"]

2. Paralelni spusteni dotazu (do 5 queries)

3. Agregace a deduplikace vysledku
   - Fuzzy matching na nazvy eventu (Levenshtein distance)
   - Slouceni informaci z vice zdroju
   - Stabilni dedupe klice: name + location + start_date

4. Strukturovana extrakce (JSON schema pro Event model)

### Date Parsing (Natural Language)

**Knihovna:** `dateparser` s konfiguraci pro multi-language support

**Podporovane formaty:**
- ISO dates: "2025-03-15", "March 2025"
- Relativni: "pristi mesic", "za 3 tydny", "next spring"
- Kvartaly: "Q1 2025", "prvni kvartal"
- Sezony: "na jare", "v lete 2025", "fall 2025"
- Rozsahy: "unor az brezen", "January-March 2025"

**Implementace:**
```
Input: "na jare 2025"
    |
    v
[dateparser.parse()] --> {start: "2025-03-01", end: "2025-05-31"}
    |
    v
[Ulozit original jako date_source pro audit]
```

**Konfigurace:**
- PREFER_DATES_FROM = "future" (preferovat budouci datumy)
- TIMEZONE = "UTC" (normalizace na UTC, zobrazeni v lokalu)
- Fallback: pokud parsing selze, pouzit raw text v query

### Data Storage (SQLite)

**Databaze:** SQLite (jednoduche, ACID, bez instalace, snadna migrace)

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

**Vyhody oproti JSON:**
- ACID transakce (zadne race conditions)
- Indexy pro rychle dotazy
- Nativni pagination (LIMIT/OFFSET)
- Snadna migrace na PostgreSQL/DuckDB v budoucnu

**Indexing pro future embeddings:**
- Kazdy event ma `raw_data` pole s puvodnim textem
- Pripraveno pro budouci vektorove embeddingy (ChromaDB, FAISS)
- Moznost pridat embedding sloupec (BLOB) bez zmeny schematu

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
- Kazdy request dostane unikatni `X-Request-ID` header
- Request ID se propaguje do vsech logu a SSE zprav
- Frontend muze pouzit pro debugging

**Metriky (logovane, ne exportovane):**
- search_duration_seconds
- events_found_count
- perplexity_api_calls_count
- perplexity_api_errors_count

**Error Handling:**
- Vsechny vyjimky logovany s request_id a stack trace
- User-friendly error messages v API responses
- Graceful degradation pri API failures

### Konfigurace a Environment

**Environment variables:**
- `PERPLEXITY_API_KEY` - API klic pro Perplexity
- `DATABASE_URL` - cesta k SQLite databazi (default: ./data/events.db)
- `LOG_LEVEL` - uroven logovani (default: INFO)
- `LOG_FORMAT` - json nebo text (default: json)
- `MAX_QUERIES_PER_SEARCH` - max queries per search (default: 5)
- `CORS_ORIGINS` - povolene CORS origins (default: http://localhost:3000)

### Security (Single-User)

**CORS konfigurace:**
- Explicitni whitelist povolenych origins
- Credentials: false (zadne cookies)
- Methods: GET, POST, DELETE

**Input validace:**
- Pydantic modely pro vsechny inputy
- Max delka stringu (prevence DoS)
- Sanitizace pred ulozenim do DB

---

## 3. Plan Prace po Fazich

### Faze 1: Zaklad projektu
**Cil:** Funkcni kostra aplikace

**Ukoly:**
- [ ] Inicializace projektu (FastAPI backend, React frontend)
- [ ] Nastaveni projektove struktury a virtualniho prostredi
- [ ] SQLite databaze setup + schema
- [ ] Zakladni FastAPI aplikace s health-check endpointem
- [ ] CORS konfigurace
- [ ] Structured logging setup
- [ ] Zakladni React aplikace s routingem

**Vysledek:** Aplikace startuje, frontend komunikuje s backendem, DB je pripravena

---

### Faze 2: Search modul a Perplexity integrace
**Cil:** Funkcni vyhledavani pres Perplexity API

**Ukoly:**
- [ ] Abstraktni SearchProvider interface
- [ ] PerplexityProvider implementace
- [ ] Query builder (prevod uzivatelskych vstupu na search queries)
- [ ] Date parser integrace (dateparser knihovna)
- [ ] Strukturovana extrakce eventu z Perplexity odpovedi
- [ ] Rate limit guardrails
- [ ] Unit testy pro search modul

**Vysledek:** Modul umi najit eventy na zaklade zadanych kriterii

---

### Faze 3: API endpoints, storage a background processing
**Cil:** Kompletni backend API s async zpracovanim

**Ukoly:**
- [ ] SQLite repository implementace (CRUD operace)
- [ ] Search endpoint (POST /api/search) s BackgroundTasks
- [ ] SSE endpoint pro streaming progressu
- [ ] Events endpoints (GET, DELETE) s paginaci
- [ ] Search status tracking
- [ ] Request ID middleware
- [ ] Error handling a validace vstupu

**Vysledek:** API je kompletni a testovatelne pres Swagger UI

---

### Faze 4: Frontend - Search formular
**Cil:** Uzivatelske rozhrani pro zadavani kriterii

**Ukoly:**
- [ ] SearchForm komponenta
- [ ] Input pro topic/category s autocomplete
- [ ] Region input s napovedy
- [ ] Date picker + volny text input
- [ ] Multi-select pro persony
- [ ] Sponsor input
- [ ] Validace formulare

**Vysledek:** Uzivatel muze zadat vsechna kriteria pro vyhledavani

---

### Faze 5: Frontend - Vysledky a detail
**Cil:** Zobrazeni a prochazeni nalezenych eventu

**Ukoly:**
- [ ] SearchProgress komponenta s SSE napojenim
- [ ] EventsTable komponenta s filtry a razenim
- [ ] EventDetail modal/stranka
- [ ] Pagination
- [ ] Export vysledku (CSV)

**Vysledek:** Kompletni uzivatelsky flow od zadani po prohlizeni vysledku

---

### Faze 6: Finalizace a polish
**Cil:** Produkcne-ready aplikace

**Ukoly:**
- [ ] Error states a empty states v UI
- [ ] Loading skeletony
- [ ] Responsive design
- [ ] README s instrukcemi pro spusteni
- [ ] End-to-end testovani

**Vysledek:** Aplikace je stabilni, pouzitelna a zdokumentovana

---

## Rizika a Mitigace

| Riziko | Pravdepodobnost | Dopad | Mitigace |
|--------|-----------------|-------|----------|
| Perplexity API rate limits | Stredni | Stredni | Rate limit guardrails, exponential backoff, graceful degradation |
| Nekvalitni/neuplna data z vyhledavani | Vysoka | Stredni | Multi-query strategie, validace vysledku, confidence scoring |
| Nestabilni extrakce strukturovanych dat | Stredni | Vysoky | Fallback na volny text, schema validace |
| Date parsing failures | Stredni | Nizky | Fallback na raw text, zachovani puvodniho vstupu |
| SQLite performance pri velkych datech | Nizka | Stredni | Indexy, pagination, migracni cesta na PostgreSQL |

---

## Technicka Specifikace

### Pozadovane zavislosti

**Backend (Python):**
- fastapi
- uvicorn
- pydantic
- httpx (pro Perplexity API)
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

### Adresarova struktura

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
