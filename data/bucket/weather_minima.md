# Weather Minima for Flight School Operations

## Overview

This document defines the weather minima for all flight school operations. All dispatch decisions must reference these minima.

## Stage-Based Weather Minima

### PPL (Private Pilot License) Stage

#### Circuit Training
- **Ceiling**: 1500 feet AGL
- **Visibility**: 5 kilometers
- **Wind**: Maximum 20 knots (crosswind component max 10 knots)

#### Navigation Training
- **Ceiling**: 2000 feet AGL
- **Visibility**: 8 kilometers
- **Wind**: Maximum 25 knots

#### Solo Flights
- **Ceiling**: 2000 feet AGL
- **Visibility**: 8 kilometers
- **Wind**: Maximum 15 knots (crosswind component max 8 knots)
- **Additional**: Instructor must be on field and available

### CPL (Commercial Pilot License) Stage

#### Circuit Training
- **Ceiling**: 1200 feet AGL
- **Visibility**: 5 kilometers
- **Wind**: Maximum 20 knots

#### Navigation Training
- **Ceiling**: 1500 feet AGL
- **Visibility**: 8 kilometers
- **Wind**: Maximum 25 knots

#### Instrument Training
- **Ceiling**: 800 feet AGL
- **Visibility**: 3 kilometers
- **Wind**: Maximum 20 knots
- **Note**: Under IFR, different rules apply per regulatory minima

### IR (Instrument Rating) Stage

#### Instrument Procedures
- **Ceiling**: 800 feet AGL
- **Visibility**: 3 kilometers
- **Wind**: Maximum 20 knots

#### Partial Panel
- **Ceiling**: 1000 feet AGL
- **Visibility**: 5 kilometers
- **Wind**: Maximum 15 knots

### ME (Multi-Engine) Stage

#### Multi-Engine Operations
- **Ceiling**: 1500 feet AGL
- **Visibility**: 5 kilometers
- **Wind**: Maximum 20 knots

#### Engine-Out Procedures
- **Ceiling**: 2000 feet AGL
- **Visibility**: 8 kilometers
- **Wind**: Maximum 15 knots

## Special Conditions

### Checkride Preparation
- Add 500 feet to ceiling requirements for all sortie types
- Add 2 kilometers to visibility requirements
- Instructor must be a check pilot or designee

### First Solo
- Requires instructor discretion above published minima
- Minimum ceiling: 2500 feet AGL
- Minimum visibility: 10 kilometers
- Maximum wind: 10 knots

### Night Operations
- Ceiling: 3000 feet AGL minimum
- Visibility: 10 kilometers minimum
- Wind: Maximum 15 knots

## Simulator Substitution Rules

The following sortie types may be conducted in simulator when weather is below minima:

1. **Instrument Procedures** - Can substitute to SIM
2. **Emergency Procedures** - Can substitute to SIM
3. **Checkride Preparation (procedures)** - Can substitute to SIM
4. **Systems Training** - Can substitute to SIM

The following CANNOT be substituted:
1. Solo flights
2. Navigation training (unless approved by Chief Instructor)
3. Checkride flights (actual checkride)
4. Circuit training (unless specifically approved)

## Weather Data Sources

- Primary: Open-Meteo API with local caching
- Fallback: Manual observation entry
- Update frequency: Every 30 minutes
- Confidence levels: High (>90%), Medium (70-90%), Low (<70%)

## Dispatch Decision Matrix

| Weather Condition | Ceiling | Visibility | Decision |
|-------------------|---------|------------|----------|
| Above minima | >= Required | >= Required | GO |
| Below minima | < Required | Any | NO_GO (convert to SIM if eligible) |
| Below minima | Any | < Required | NO_GO (convert to SIM if eligible) |
| Unknown | Unknown | Unknown | NEEDS_REVIEW |

## Emergency Procedures

If weather deteriorates during flight:
1. Contact dispatch immediately
2. Follow diversion procedures if necessary
3. Land at nearest suitable airport if below personal minima

## Document Control

- Version: 1.0
- Effective Date: 2024-01-01
- Review Date: 2024-07-01
- Authority: Chief Flight Instructor
