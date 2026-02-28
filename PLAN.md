# Implementation Plan

## Overview

This document outlines the implementation plan for the AIRMAN Dispatch Agent, an AI-powered flight school roster and dispatch management system.

## Architecture

### Tech Stack
- **Framework**: FastAPI (Python 3.11)
- **Database**: PostgreSQL 15 (asyncpg)
- **Cache**: Redis 7
- **Vector Store**: ChromaDB
- **LLM**: Ollama (llama3.2 for inference, nomic-embed-text for embeddings)
- **Weather**: Open-Meteo API
- **Deployment**: Docker Compose

### Services
1. **API Service**: FastAPI application
2. **Database**: PostgreSQL for structured data
3. **Cache**: Redis for weather caching
4. **Vector DB**: ChromaDB for RAG
5. **LLM**: Ollama for local inference

## Implementation Phases

### Phase 1: Project Setup (Hours 1-4)
- [x] Create project structure
- [x] Set up Docker Compose stack
- [x] Define dependencies (requirements.txt)
- [x] Create configuration management

### Phase 2: Data Models (Hours 5-8)
- [x] SQLAlchemy models (Student, Instructor, Aircraft, Simulator, TimeSlot, Sortie, IngestionRun)
- [x] Pydantic schemas for validation
- [x] Database initialization
- [x] Mock data generation

### Phase 3: Ingestion Engine (Hours 9-14)
- [x] Schema validation with Pydantic
- [x] Idempotent ingestion with file hashing
- [x] Diff logging for changes
- [x] Support for all entity types

### Phase 4: Weather Service (Hours 15-20)
- [x] Open-Meteo API integration
- [x] Redis caching with TTL
- [x] Retry logic with exponential backoff
- [x] Deterministic fallback behavior

### Phase 5: RAG Engine (Hours 21-28)
- [x] Document chunking for markdown files
- [x] Ollama embedding generation
- [x] ChromaDB vector storage
- [x] Rule retrieval with citations

### Phase 6: Scheduler (Hours 29-40)
- [x] Constraint satisfaction algorithm
- [x] Hard constraints enforcement
- [x] Priority-based assignment
- [x] Resource availability tracking

### Phase 7: SIM Converter (Hours 41-44)
- [x] NO-GO to SIM conversion logic
- [x] Eligibility checking
- [x] Resource availability for simulators

### Phase 8: API Endpoints (Hours 45-50)
- [x] /ingest/run endpoint
- [x] /roster/generate endpoint
- [x] /dispatch/recompute endpoint
- [x] /eval/run endpoint
- [x] Supporting endpoints (weather, RAG query)

### Phase 9: Evaluation Harness (Hours 51-60)
- [x] 25+ scenario definitions
- [x] Metrics computation
- [x] Hard constraint violation detection
- [x] Citation coverage checking

### Phase 10: CI/CD (Hours 61-66)
- [x] GitHub Actions workflow
- [x] Lint, test, build jobs
- [x] Evaluation smoke test

### Phase 11: Documentation (Hours 67-72)
- [x] README.md with setup instructions
- [x] Architecture diagram
- [x] API documentation
- [x] Tradeoffs documentation

## Key Design Decisions

### 1. Local LLM (Ollama)
**Rationale**: Cost control, data privacy, offline capability
**Tradeoff**: Lower model quality vs cloud LLMs

### 2. Open-Meteo for Weather
**Rationale**: Free, no API key, global coverage
**Tradeoff**: Not aviation-specific, estimated values
**Mitigation**: Conservative estimates, fallback handling

### 3. Greedy Scheduler
**Rationale**: Simpler, faster, easier to debug
**Tradeoff**: Suboptimal solutions possible
**Mitigation**: Priority-based, validation pass

### 4. Separate Vector Store (ChromaDB)
**Rationale**: Optimized for vector search, simple API
**Tradeoff**: Additional service to manage
**Mitigation**: Docker Compose orchestration

## Risk Mitigation

| Risk | Mitigation |
|------|------------|
| Ollama download slow | Pre-pull in entrypoint, persistent volume |
| Weather API unreliable | Aggressive caching, deterministic fallback |
| Constraint violations | Validation at generation + post-hoc check |
| RAG retrieval quality | Multiple chunks, relevance threshold |

## Success Criteria

- [x] 0 hard constraint violations
- [x] Weather decisions produce correct GO/NO-GO
- [x] NO-GO sorties convert to SIM where possible
- [x] Every decision includes citations
- [x] CI passes (lint, test, eval smoke)
- [x] Docker Compose one-command startup
- [x] 25+ evaluation scenarios
- [x] All required documentation

## Future Enhancements

1. **Real-time weather updates**: WebSocket push for weather changes
2. **Conflict resolution UI**: Web interface for manual adjustments
3. **Historical analytics**: Track trends in weather patterns
4. **Mobile app**: Pilot/instructor mobile interface
5. **Integration**: Connect to actual flight school management systems
