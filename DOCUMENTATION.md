# PMO AI Assistant — Technical Documentation & Project Flow

The **PMO AI Assistant** is a web-based dashboard and analytics platform designed to consolidate weekly project status reports (PowerPoint format) and contract procurement sheets (Excel format) into a unified, interactive executive dashboard. It automates change tracking between reporting periods, aggregates key performance indicators (KPIs), matches contract statuses with project initiatives, and uses LLMs (via the Groq API) to generate high-level executive summaries and change narratives.

---

## 1. Project Architecture

The application is structured as a lightweight Python backend running a simple standard-library HTTP server, coupled with a pure HTML, CSS, and JavaScript frontend.

```mermaid
graph TD
    A[Frontend Dashboard - Browser] -->|Upload PPTX + XLSX| B[app/server.py]
    B -->|Parse, Correlate, Analyze| C[app/dashboard_service.py]
    C -->|Extract Use Cases| D[pptx Parser]
    C -->|Extract Contracts| E[openpyxl Parser]
    C -->|Fuzzy Match| F[SequenceMatcher]
    C -->|Diff with Past Data| G[Snapshot Manager]
    C -->|Generate Narrative| H[Groq AI / Local Rules]
    H -->|Return JSON| B
    B -->|JSON Response| A
```

### File Structure:
*   [app/server.py](file:///c:/Users/m8a8a/Documents/Codex/2026-07-09/pmo-ai-assistant-1-weekly-tracker/app/server.py): Implements the HTTP server (using `http.server.ThreadingHTTPServer`), defines routes, parses multipart uploads, and serves static frontend assets.
*   [app/dashboard_service.py](file:///c:/Users/m8a8a/Documents/Codex/2026-07-09/pmo-ai-assistant-1-weekly-tracker/app/dashboard_service.py): The core business logic layer. Handles file ingestion, heuristic parsing, fuzzy string matching, change logs calculation, Groq API integration, and snapshot storage.
*   [app/static/](file:///c:/Users/m8a8a/Documents/Codex/2026-07-09/pmo-ai-assistant-1-weekly-tracker/app/static/): Contains the frontend code.
    *   [index.html](file:///c:/Users/m8a8a/Documents/Codex/2026-07-09/pmo-ai-assistant-1-weekly-tracker/app/static/index.html): The markup structure of the executive dashboard, featuring navigation tabs and KPI displays.
    *   [styles.css](file:///c:/Users/m8a8a/Documents/Codex/2026-07-09/pmo-ai-assistant-1-weekly-tracker/app/static/styles.css): Custom CSS styles following a premium dark-themed styling standard.
    *   [app.js](file:///c:/Users/m8a8a/Documents/Codex/2026-07-09/pmo-ai-assistant-1-weekly-tracker/app/static/app.js): Handles file uploading, triggers endpoints, processes dashboard JSON payloads, and renders graphs/tables.
*   `data/snapshots/`: Directory for storing historical runs (`<timestamp>.json`) and the latest state tracker (`latest.json`).
*   [requirements.txt](file:///c:/Users/m8a8a/Documents/Codex/2026-07-09/pmo-ai-assistant-1-weekly-tracker/requirements.txt): Lists external dependencies needed for Render or production environment deployments.

---

## 2. Core Project Flow

When a user interacts with the application and uploads files, the request follows a strict sequential pipeline:

```mermaid
sequenceDiagram
    autonumber
    User->>Frontend: Select PPTX + XLSX & click 'Generate'
    Frontend->>Server: POST /api/analyze (Multipart Form)
    Server->>Service: analyze_files(pptx_bytes, xlsx_bytes)
    Service->>Service: Parse PPTX (Extract use cases & milestones)
    Service->>Service: Parse XLSX (Extract contract states & vendors)
    Service->>Service: Fuzzy Match names (SequenceMatcher)
    Service->>Service: Load previous snapshot from data/snapshots/latest.json
    Service->>Service: Diff current vs previous data (Generate Change Logs)
    Service->>Service: Request Executive Summary (Groq API or local fallback)
    Service->>Service: Save new snapshot to data/snapshots/latest.json & <timestamp>.json
    Service->>Server: Return full dashboard JSON payload
    Server->>Frontend: Response (HTTP 200 OK)
    Frontend->>User: Re-render charts, KPIs, summaries, and tables
```

### Step 1: File Upload & Ingestion
*   The frontend uses a standard HTML form. The user must provide both files:
    1.  **Weekly Tracker (PowerPoint)** containing slides describing specific use cases.
    2.  **Contract Tracker (Excel)** tracking procurement progress, vendors, and approval status.
*   Files are transferred via a `multipart/form-data` request to `/api/analyze`.

### Step 2: Extraction & Parsing (Server-Side)
*   **PowerPoint Parsing (`pptx` library)**:
    *   Iterates through each slide. If the slide contains structured shapes or tables, it parses them.
    *   It detects sections using keyword matching (`LABEL_ALIASES`) to identify fields like:
        *   RAG Status (Green, Amber, Red)
        *   Progress Percentage (e.g., `80%`)
        *   Last Week Updates
        *   Activities Planned for the Next 2 Weeks
        *   Issues & Risks
        *   Support Required
        *   Target Go-Live date
*   **Excel Parsing (`openpyxl` library)**:
    *   Finds the header row containing columns matching `CONTRACT_FIELD_ALIASES` (e.g., `use_case`, `vendor`, `status`, `approvals`, `next_step`).
    *   Iterates through rows to extract matching contract information.

### Step 3: Fuzzy Correlation
*   Because names in slides might not match Excel rows exactly, the service performs **Fuzzy Matching** (using Python's standard library `difflib.SequenceMatcher`).
*   If a slide title matches a contract use case name above a specific similarity threshold, it merges them, assigning the contract status, vendor, and next steps to the use case dashboard entry.

### Step 4: Snapshot Loading & Diffing
*   The application reads the previous week's state from `data/snapshots/latest.json`.
*   It compares the newly parsed project statuses against the old ones to detect changes:
    *   **New projects** added.
    *   **RAG Status changes** (e.g., Green to Amber).
    *   **Significant progress jumps** in percentage.
    *   **New issues or risks** raised.

### Step 5: AI Summarization (Groq API)
*   If `GROQ_API_KEY` is present in the environment variables:
    *   The service packages the changes, project analytics, and metrics into a prompt payload.
    *   It invokes the Groq chat completions endpoint (`/chat/completions`) using the `llama-3.3-70b-versatile` model.
    *   The model returns a JSON response containing a natural language Executive Summary, Highlights, Lowlights, and a Change Narrative.
*   If `GROQ_API_KEY` is not present, it falls back to a deterministic, local rules-based generator (`build_highlights` / `build_lowlights`).

### Step 6: Saving Snapshots
*   The raw results are persisted in `data/snapshots/` as:
    *   `<timestamp>.json` (for historical tracking).
    *   `latest.json` (replacing the previous snapshot to serve as the baseline for the next upload).

---

## 3. Endpoints & Communication API

The backend is built around a single server file `server.py` exposing the following HTTP routes:

### 1. `GET /` or `/index.html`
Serves the compiled dashboard page.

### 2. `GET /styles.css` & `GET /app.js`
Serves static styling and frontend scripts.

### 3. `GET /api/dashboard`
Reads `latest.json` from disk and returns the current dashboard data. If no files have been uploaded yet, it returns a blank structure.
*   **Response Status**: `200 OK`
*   **Payload Schema**:
    ```json
    {
      "week": "2026-W29",
      "generated_at": "2026-07-16T12:00:00",
      "kpis": [
        { "label": "Total Use Cases", "value": 15, "delta": "+2 since last week", "trend": "up", "color": "#315efb" }
      ],
      "use_cases": [
        {
          "id": "UC-01",
          "name": "Cargo Loading Optimization",
          "businessFunction": "Shipping",
          "logicalGroup": "Operations",
          "deliveryModel": "Hybrid",
          "partner": "EY",
          "status": "In Development",
          "risk": "Amber",
          "goLive": "Q3 2026",
          "lastUpdate": "Completed UI integration tests."
        }
      ],
      "contracts": [],
      "changes": [],
      "summary": "AI Generated text...",
      "highlights": [],
      "lowlights": [],
      "riskBreakdown": []
    }
    ```

### 4. `GET /api/ai-status`
Returns whether the Groq API key is configured.
*   **Response Schema**:
    ```json
    {
      "configured": true,
      "model": "llama-3.3-70b-versatile"
    }
    ```

### 5. `POST /api/analyze`
Accepts `multipart/form-data` with `weeklyTracker` (PPTX) and `contractTracker` (XLSX). Processes files, updates the snapshot, and returns the compiled dashboard JSON.

---

## 4. Key Configurations & Environment Variables

| Variable | Default Value | Description |
| :--- | :--- | :--- |
| `GROQ_API_KEY` | *None* | Required for AI generation. If missing, local rule-based text is generated. |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | The LLM used to compile narratives. |
| `PORT` | `8000` | Port the HTTP server listens on (automatically updated by Render). |
| `HOST` | `0.0.0.0` | Host interface the server binds to (requires `0.0.0.0` for web access). |
