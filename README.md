# AIRMAN Dispatch Agent

AI-powered flight school dispatch and roster management system. Automatically generates 7-day rosters, makes weather-aware GO/NO-GO decisions, and converts NO-GO sorties to simulator sessions when eligible.

## Quick Start

```bash
# Clone and start services
docker compose up

# Wait for Ollama models to download (first run takes ~5-10 minutes)

# Ingest data from bucket
curl -X POST http://localhost:8000/api/v1/ingest/run

# Ingest rules into RAG
curl -X POST http://localhost:8000/api/v1/rag/ingest

# Generate roster with weather decisions
curl -X POST http://localhost:8000/api/v1/roster/generate \
  -H "Content-Type: application/json" \
  -d '{"week_start": "2024-03-01", "base_icao": "VOBG"}'

# Run evaluation harness
curl -X POST http://localhost:8000/api/v1/eval/run
```

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     AIRMAN Dispatch Agent                        │
├─────────────────────────────────────────────────────────────────┤
│  FastAPI Service                                                 │
│  ├── /ingest/run        - Data ingestion & validation            │
│  ├── /roster/generate   - 7-day roster generation                │
│  ├── /dispatch/recompute - Weather-triggered reallocation        │
│  └── /eval/run          - Evaluation harness                     │
├─────────────────────────────────────────────────────────────────┤
│  Agent Core                                                      │
│  ├── Ingestion Engine   - Schema validation, idempotent loads    │
│  ├── Roster Scheduler   - Constraint satisfaction solver         │
│  ├── Weather Service    - Open-Meteo integration, caching        │
│  ├── RAG Engine         - Ollama + ChromaDB for rules            │
│  └── Dispatch Decider   - GO/NO-GO with citations                │
├─────────────────────────────────────────────────────────────────┤
│  Data Layer                                                      │
│  ├── PostgreSQL         - Structured data (students, etc)        │
│  ├── Redis              - Weather cache, session state           │
│  └── ChromaDB           - Vector store for RAG                   │
└─────────────────────────────────────────────────────────────────┘
```

## Features

### Automated Ingestion
- Validates input schemas using Pydantic
- Idempotent re-runs (same input doesn't duplicate)
- Logs diffs between runs
- Supports students, instructors, aircraft, simulators, time slots

### Weather Integration
- Open-Meteo API for free weather data
- Redis caching with 30-minute TTL
- Retries with exponential backoff
- Deterministic fallback to NEEDS_REVIEW when unavailable

### RAG Grounding
- Local LLM (Ollama) with llama3.2 model
- Vector search over weather_minima.md and dispatch_rules.md
- Every dispatch decision includes citations
- Nomic-embed-text for embeddings

### Roster Generation
- 7-day draft roster with constraint satisfaction
- Hard constraints enforced:
  - No double-booking (student/instructor/aircraft)
  - Instructor rating must match sortie type
  - Duty hour limits and rest rules
  - Maintenance blocks respected
  - Solo eligibility verified

### Weather-Aware Dispatch
- GO/NO-GO decisions based on weather minima
- Stage-specific minima (PPL, CPL, IR, ME)
- Sortie-type specific rules
- Automatic SIM conversion for eligible NO-GO sorties

### Evaluation Harness
- 25+ predefined scenarios
- Metrics tracked:
  - Hard constraint violation rate (target: 0)
  - Roster coverage (scheduled/required)
  - Weather decision accuracy
  - SIM conversion correctness
  - Citation coverage (>= 1 per decision)

## API Documentation

Once running, view interactive docs at: http://localhost:8000/docs

### Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/ingest/run` | POST | Ingest data from bucket |
| `/api/v1/roster/generate` | POST | Generate 7-day roster |
| `/api/v1/dispatch/recompute` | POST | Recompute for weather change |
| `/api/v1/weather/{icao}` | GET | Get weather for airport |
| `/api/v1/rag/ingest` | POST | Ingest rules into RAG |
| `/api/v1/rag/query` | POST | Query rules with context |
| `/api/v1/eval/run` | POST | Run evaluation scenarios |
| `/api/v1/eval/scenarios` | GET | List available scenarios |
| `/api/v1/health` | GET | Health check |

## Tradeoffs

### Local LLM (Ollama) vs OpenAI

**Pros:**
- Zero API costs
- Works offline
- Data stays local
- No rate limits

**Cons:**
- Requires more compute resources
- Model quality tradeoffs (llama3.2 is smaller than GPT-4)
- First download takes time

**Decision:** Chose local LLM for cost control and data privacy in a flight school environment.

### Open-Meteo vs Aviation Weather APIs

**Pros:**
- Free, no API key required
- Generous rate limits
- Global coverage

**Cons:**
- Not aviation-specific (no METAR/TAF)
- Ceiling/visibility estimated from cloud cover
- Less accurate for aviation use

**Mitigation:** Conservative estimates, NEEDS_REVIEW fallback, manual override capability.

### Greedy Scheduler vs Constraint Solver

**Pros:**
- Simpler implementation
- Faster execution
- Easier to debug

**Cons:**
- May not find optimal solution
- Could leave gaps

**Mitigation:** Priority-based assignment, validation pass, human review for edge cases.

## Project Structure

```
airman-dispatch/
├── docker-compose.yml          # Full stack orchestration
├── Dockerfile                  # API service image
├── requirements.txt            # Python dependencies
├── src/
│   ├── main.py                 # FastAPI application
│   ├── config.py               # Settings
│   ├── database.py             # SQLAlchemy setup
│   ├── models/                 # SQLAlchemy models
│   ├── schemas/                # Pydantic schemas
│   ├── services/               # Business logic
│   │   ├── ingestion.py
│   │   ├── weather.py
│   │   ├── rag_engine.py
│   │   ├── scheduler.py
│   │   ├── dispatch.py
│   │   ├── sim_converter.py
│   │   └── evaluation.py
│   ├── agents/                 # Agent orchestration
│   └── api/
│       └── routes.py           # API endpoints
├── data/
│   ├── bucket/                 # Input data files
│   │   ├── students.json
│   │   ├── instructors.json
│   │   ├── aircraft.json
│   │   ├── simulators.json
│   │   ├── time_slots.json
│   │   ├── weather_minima.md
│   │   └── dispatch_rules.md
│   └── scenarios/              # Evaluation scenarios
├── tests/
│   ├── unit/
│   ├── integration/
│   └── eval/
└── .github/workflows/
    └── ci.yml                  # CI/CD pipeline
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | postgresql+asyncpg://postgres:postgres@db:5432/airman | PostgreSQL connection |
| `REDIS_URL` | redis://redis:6379 | Redis connection |
| `OLLAMA_URL` | http://ollama:11434 | Ollama API endpoint |
| `CHROMA_URL` | http://chroma:8000 | ChromaDB endpoint |
| `BUCKET_PATH` | ./data/bucket | Data bucket path |
| `WEATHER_CACHE_TTL` | 1800 | Weather cache TTL (seconds) |

## Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run linting
ruff check src/
black --check src/
mypy src/

# Run tests
pytest tests/ -v

# Run with hot reload
uvicorn src.main:app --reload
```

## Sample API Calls

### Generate Roster
```bash
curl -X POST http://localhost:8000/api/v1/roster/generate \
  -H "Content-Type: application/json" \
  -d '{
    "week_start": "2024-03-01",
    "base_icao": "VOBG"
  }'
```

### Query Rules
```bash
curl -X POST http://localhost:8000/api/v1/rag/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "weather minima for solo flight",
    "stage": "PPL",
    "sortie_type": "SOLO"
  }'
```

### Recompute Dispatch
```bash
curl -X POST "http://localhost:8000/api/v1/dispatch/recompute?target_date=2024-03-01&base_icao=VOBG"
```

## Evaluation Results

Run the evaluation harness:
```bash
curl -X POST http://localhost:8000/api/v1/eval/run
```

Expected metrics:
- Hard constraint violations: 0
- Citation coverage: >= 90%
- Weather accuracy: >= 80%

## License

MIT License - See LICENSE file

## Support

For issues and questions, please open a GitHub issue.
