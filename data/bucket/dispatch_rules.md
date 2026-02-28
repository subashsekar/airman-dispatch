# Dispatch Rules and Constraints

## Duty Time Limits

### Instructor Duty Hours
- **Maximum per day**: 8 hours
- **Maximum consecutive days**: 6 days
- **Minimum rest between duty periods**: 10 hours
- **Maximum sorties per day**: 6 sorties

### Student Limits
- **Maximum sorties per day**: 2 sorties (3 for CPL/IR students)
- **Maximum flight hours per day**: 4 hours
- **Minimum rest between sorties**: 1 hour

## Pairing Constraints

### Rating Requirements
- Student stage must match instructor rating
- PPL students require instructor with CIRCUITS or NAV rating
- CPL students require instructor with appropriate CPL rating
- IR students require instructor with INSTRUMENT rating
- ME students require instructor with MULTI_ENGINE rating

### Solo Flight Requirements
- Student must be solo-eligible (solo_eligible flag)
- Instructor must have SOLO authorization rating
- Instructor must be on field during solo flight
- Weather must meet solo minima (see weather_minima.md)

### Checkride Requirements
- Checkride prep requires CHECK_PILOT rating
- Actual checkrides require CHECK_PILOT rating
- Check pilot must be current (within 90 days)

## Aircraft Constraints

### Maintenance Status
- **Available**: Can be scheduled
- **Maintenance**: Cannot be scheduled
- **Unavailable**: Cannot be scheduled

### Type Matching
- Student stage must be compatible with aircraft type
- PPL students: C172, PA28
- CPL students: C172, PA28, BE76
- IR students: C172, PA28 (IFR equipped)
- ME students: BE76 (multi-engine)

## Simulator Constraints

### Availability
- Maximum sessions per day per simulator
- Must have sim instructor for simulator sessions
- Some simulators require booking in advance

### Substitution Rules
- See weather_minima.md for eligible sortie types
- Sim instructor must be available
- Student must be eligible for simulator training

## Scheduling Constraints

### Time Slot Allocation
- Each slot can have only one sortie
- No double-booking of students
- No double-booking of instructors
- No double-booking of aircraft/simulators

### Priority Rules
1. Priority 5 (highest) students get first choice
2. Priority 4 students get second choice
3. Checkride prep has priority over regular training
4. Solo flights scheduled during optimal weather windows

### Daily Limits
- Maximum 6 sorties per instructor per day
- Maximum 2-3 sorties per student per day (depending on stage)
- Aircraft maintenance windows must be respected

## Rest Rules

### Instructor Rest
- 10 hours minimum between end of one duty period and start of next
- 24 hours rest required after 6 consecutive duty days
- Maximum 40 hours per week

### Student Rest
- 1 hour minimum between sorties
- No more than 4 hours flight time per day
- Adequate preparation time between ground school and flight

## Currency Requirements

### Instructor Currency
- Must have flown within 90 days for each rating held
- Instrument rating requires 6 approaches in last 6 months
- Check pilot requires annual renewal

### Student Currency
- Solo students: must have flown within 14 days
- Night operations: must have 3 landings in last 90 days
- Instrument students: must have 6 hours instrument time in last 6 months

## Weather-Related Constraints

### Dispatch Decision Authority
- Automated system provides recommendation
- Chief Instructor has final authority
- Students may decline flight even if GO decision

### Weather Monitoring
- Weather checked at dispatch time
- Continuous monitoring for long sorties
- Re-computation triggered on significant weather changes

## Emergency and Exception Procedures

### Weather Deterioration
- If weather drops below minima after dispatch:
  - Contact dispatch immediately
  - Return to base or divert as appropriate
  - File report on return

### Equipment Failure
- Aircraft: Return to maintenance, reschedule affected sorties
- Simulator: Attempt repair, reschedule if >30 minutes
- Weather station: Use backup sources or manual entry

### Instructor Unavailability
- Sick call: Reassign students to available instructors
- Last-minute: Convert to solo if eligible, else reschedule
- Training: Mark as unavailable during training periods

## Documentation Requirements

### Required Records
- All sorties must be logged
- Weather at time of dispatch recorded
- Dispatch decision and reasons documented
- Citations to applicable rules included

### Audit Trail
- Changes to roster logged
- Weather updates timestamped
- Manual overrides documented with reason

## Compliance

### Regulatory Compliance
- All operations comply with local aviation regulations
- Student/instructor ratios maintained
- Training syllabus followed

### School Policy
- These rules supplement regulatory requirements
- Chief Instructor may grant exceptions in writing
- Violations reported to Chief Flight Instructor

## Document Control

- Version: 1.0
- Effective Date: 2024-01-01
- Review Date: 2024-07-01
- Authority: Chief Flight Instructor
