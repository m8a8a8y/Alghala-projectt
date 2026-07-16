# PMO AI Assistant Blueprint

## What This MVP Demonstrates

This prototype turns the weekly PMO reporting idea into a single executive-facing dashboard.

It demonstrates:

- one landing page for weekly leadership reporting
- KPI cards for delivery health
- AI-generated highlights and lowlights
- executive summary view for all use cases
- partner selection and contracts visibility
- IT enablers tracking
- weekly change detection

## Proposed Product Flow

1. Upload `Weekly Tracker.pptx`
2. Upload `Contract Tracker.xlsx`
3. Extract structured fields from both files
4. Compare this week's values against the previous snapshot
5. Generate executive summaries and risk statements
6. Publish one dashboard and one executive summary output

## Core Data Model

### Use Case

- name
- business owner
- delivery status
- rag status
- start date
- finish date
- revised dates
- milestones
- last week updates
- next two weeks plan
- issues
- risks
- support required
- go-live quarter

### Contract

- use case
- vendor
- contract status
- approvals status
- contracting stage
- next step
- pending days

### IT Enabler

- enabler name
- current status
- progress percent
- blocker
- dependency owner

### Weekly Change

- entity type
- entity name
- changed field
- previous value
- current value
- change summary
- change severity

## Recommended System Modules

### 1. Ingestion Layer

- PowerPoint parser for weekly tracker slides
- Excel parser for contract tracker rows
- file validation and sheet/slide mapping

### 2. Structuring Layer

- convert free text into normalized project fields
- map each use case to one record
- map contract rows to use cases

### 3. AI Analysis Layer

- summarize weekly updates
- detect highlights and lowlights
- classify risks and issues
- identify delays, milestone completions, and support needs

### 4. Comparison Layer

- compare against prior weekly snapshot
- detect new risks, changed dates, status changes, and contract movement

### 5. Output Layer

- executive dashboard
- executive summary page
- downloadable weekly snapshot
- history of previous weeks

## MVP Scope Recommendation

Phase 1 should focus on:

- upload two files manually
- parse selected standard sections only
- generate one dashboard
- generate executive summary text for each use case
- detect weekly changes

Phase 2 can add:

- historical archive
- trend charts
- smart risk categorization
- notifications
- role-based views

## Suggested Next Build Step

The next engineering step is to add a lightweight backend that:

- accepts the weekly PowerPoint and contracts Excel files
- converts them into structured JSON
- stores the current week and previous week snapshots
- feeds the dashboard with real data instead of demo data
