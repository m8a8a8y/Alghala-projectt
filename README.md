# PMO AI Assistant

Local MVP for turning the weekly PMO PowerPoint tracker and contract Excel tracker into one executive dashboard.

## What it does

- uploads the weekly tracker `PPTX`
- uploads the contract tracker `XLSX`
- extracts use cases, status updates, risks, support needed, and go-live signals
- reads contract rows and partner status
- generates highlights and lowlights using Groq when `GROQ_API_KEY` is configured
- compares the current upload against the last saved snapshot
- stores snapshots under `data/snapshots`

## Groq AI setup

The app uses Groq for the executive summary, highlights, lowlights, and change narrative after files are uploaded.

Set your key before starting the app:

```powershell
$env:GROQ_API_KEY="your_groq_api_key_here"
```

Or create a local `.env` file in the project root:

```text
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

Optional model override:

```powershell
$env:GROQ_MODEL="llama-3.3-70b-versatile"
```

If `GROQ_API_KEY` is not set, the dashboard still works with local rule-based summaries.

## How to run

### Option 1

Double-click:

`start_pmo_ai_assistant.bat`

### Option 2

Run from terminal:

```powershell
& "C:\Users\m8a8a\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -m app.server
```

Then open:

`http://127.0.0.1:8000`

## Project structure

- `app/server.py`: local web server and API
- `app/dashboard_service.py`: file parsing, comparison, KPI generation, snapshots
- `app/static/`: frontend dashboard
- `data/snapshots/`: saved weekly outputs for change detection

## Notes

- if no previous snapshot exists, the app waits for your uploaded weekly files
- after the first successful upload, the latest result is saved and used for next-week comparison
- the parser is heuristic-based, so it works best when the PowerPoint contains recognizable labels such as:
  - `Critical Milestones`
  - `RAG Status`
  - `Last Week Updates`
  - `Activities Planned in the Next 2 Weeks`
  - `Issues & Risks`
  - `Support Required`

## Suggested next phase

- improve slide layout-specific extraction rules for your exact tracker template
- add export to PowerPoint executive summary
- add history page and trend charts
- add editable mapping rules for contract columns
