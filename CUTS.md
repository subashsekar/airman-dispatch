# CUTS.md - What Was Cut or Simplified

## Overview

This document tracks features that were cut or simplified to meet the 72-hour deadline while maintaining core functionality.

## Cuts Made

### 1. Advanced Constraint Solver
**Original Plan**: Use OR-Tools CP-SAT solver for optimal scheduling
**What We Did**: Custom greedy scheduler with backtracking
**Reason**: Simpler implementation, sufficient for demo
**Impact**: May not find globally optimal solutions

### 2. Real-time Weather Updates
**Original Plan**: WebSocket push notifications for weather changes
**What We Did**: Polling-based weather fetch with caching
**Reason**: Simpler architecture, sufficient for demo
**Impact**: Delayed weather change detection

### 3. Web UI
**Original Plan**: React-based frontend for roster visualization
**What We Did**: API-only, JSON responses
**Reason**: Time constraint, API is sufficient for evaluation
**Impact**: Requires curl/API client for interaction

### 4. Advanced RAG Features
**Original Plan**: Multi-hop reasoning, chain-of-thought citations
**What We Did**: Single-hop retrieval with basic citations
**Reason**: Complexity, current approach meets requirements
**Impact**: Less sophisticated rule interpretation

### 5. Machine Learning Models
**Original Plan**: Train custom models for weather prediction
**What We Did**: Use Open-Meteo API directly
**Reason**: Scope reduction, external API sufficient
**Impact**: Less control over weather data quality

### 6. Multi-airport Support
**Original Plan**: Support multiple base airports simultaneously
**What We Did**: Single base airport per roster
**Reason**: Simpler data model, sufficient for demo
**Impact**: Need separate rosters for different bases

### 7. SMS/Email Notifications
**Original Plan**: Send notifications for dispatch changes
**What We Did**: API responses only
**Reason**: Out of scope for core functionality
**Impact**: Manual checking required

### 8. Detailed Audit Logging
**Original Plan**: Comprehensive audit trail with user actions
**What We Did**: Basic change tracking in ingestion
**Reason**: Time constraint
**Impact**: Less detailed history

## Simplifications

### 1. Weather Data
**Simplified**: Estimated ceiling from cloud cover percentage
**Full Solution**: Aviation-specific METAR/TAF parsing
**Reason**: Open-Meteo doesn't provide aviation data

### 2. Instructor Currency
**Simplified**: 90-day hard limit check
**Full Solution**: Complex regulatory currency rules
**Reason**: Regulatory complexity varies by jurisdiction

### 3. Aircraft Type Matching
**Simplified**: Stage-based type restrictions
**Full Solution**: Individual student endorsements
**Reason**: Simpler data model

### 4. Simulator Substitution
**Simplified**: Fixed list of eligible sortie types
**Full Solution**: Dynamic eligibility based on training progress
**Reason**: Would require more student state tracking

## What Was Preserved

All mandatory requirements from the specification were implemented:

1. ✅ Automated ingestion with validation
2. ✅ Weather integration with caching
3. ✅ RAG grounding on rules
4. ✅ Roster generation with hard constraints
5. ✅ Weather minima behavior
6. ✅ Evaluation harness (25+ scenarios)
7. ✅ CI/CD pipeline
8. ✅ Docker Compose deployment

## Future Work

Items cut could be added in future iterations:

1. Implement OR-Tools for optimal scheduling
2. Add WebSocket support for real-time updates
3. Build React frontend
4. Enhance RAG with multi-hop reasoning
5. Add notification system
6. Support multiple airports
7. Implement detailed audit logging
