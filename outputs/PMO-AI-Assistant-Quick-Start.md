# PMO AI Assistant Quick Start

## What was built

A local MVP project was created in the project root.

Main entry points:

- `start_pmo_ai_assistant.bat`
- `app/server.py`
- `app/static/`
- `README.md`

## How to use it

1. Run `start_pmo_ai_assistant.bat`
2. Open `http://127.0.0.1:8000`
3. Upload:
   - the weekly tracker `PPTX`
   - the contract tracker `XLSX`
4. Click `Generate Executive Summary`

## What it does now

- reads weekly tracker slides
- reads contract tracker rows
- extracts use case status, risks, go-live signals, and support required
- extracts contract partner status and next steps
- generates highlights and lowlights
- stores snapshots for weekly change detection

## Current MVP limitation

The PowerPoint extraction is heuristic-based and works best when the tracker keeps consistent labels such as:

- `Critical Milestones`
- `RAG Status`
- `Last Week Updates`
- `Activities Planned in the Next 2 Weeks`
- `Issues & Risks`
- `Support Required`
