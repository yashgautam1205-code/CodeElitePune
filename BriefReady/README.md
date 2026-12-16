# BriefReady

BriefReady is a local-first project brief assistant built for the Round 2 MAYAVI prototype. It turns an informal client request into evidence-linked confirmed requirements, unclear language findings, missing decisions, an editable draft brief, a deliverables checklist and prioritised client questions.

## Stack

- Frontend: React, TypeScript, Vite, Tailwind CSS, Lucide React
- Backend: Python, FastAPI, Pydantic
- Tests: Pytest, Vitest, Testing Library

## Architecture

```text
BriefReady/
  frontend/
    src/
      services/
      types.ts
      App.tsx
      styles.css
  backend/
    app/
      analyzers/
      generators/
      models/
      routes/
      services/
    tests/
  README.md
```

The rule-based engine is intentionally local and does not use an external AI API. It preserves the original request and attaches exact character offsets to evidence that can be linked.

## Prerequisites

- Windows PowerShell
- Node.js 18 or newer
- npm
- Python 3.11 or newer

## Install and run on Windows

Open PowerShell in the project directory.

### 1. Create the backend environment

```powershell
cd C:\CodeElitePune\BriefReady\backend
py -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Keep this terminal open. The API runs at `http://127.0.0.1:8000`.

API health:

```text
GET http://127.0.0.1:8000/api/health
```

### 2. Start the frontend

Open a second PowerShell window:

```powershell
cd C:\CodeElitePune\BriefReady\frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Tests

Backend:

```powershell
cd C:\CodeElitePune\BriefReady\backend
& .\.venv\Scripts\Activate.ps1
pytest -q
```

Frontend:

```powershell
cd C:\CodeElitePune\BriefReady\frontend
npm test
npm run build
npx playwright install chromium
npm run test:e2e
```

## API

`POST /api/analyse`

```json
{
  "request_text": "Build a modern website quickly.",
  "locale": "en"
}
```

The response contains `original_text`, `confirmed`, `unclear`, `missing`, `vague_terms`, `draft_brief`, `checklist`, and `questions`.

## Example workflow

Try:

```text
Create a five-page portfolio website for a photographer. Include a gallery and contact form. Deliver it by 30 January 2027.
```

BriefReady should confirm the portfolio website, photographer context, five pages, gallery, contact form and delivery date. Budget, hosting, content ownership and other unspecified decisions remain “To be confirmed”.

## Privacy

Analysis is kept in application state. The backend does not save or log client request text. The interface warns users not to paste passwords, access tokens, payment details or sensitive personal information.

## Configuration

The backend accepts optional CORS origins:

```powershell
$env:BRIEFREADY_CORS_ORIGINS="http://localhost:5173,http://127.0.0.1:5173"
python -m uvicorn app.main:app --reload --port 8000
```

The frontend can use a separately hosted API:

```powershell
$env:VITE_API_BASE_URL="http://127.0.0.1:8000"
npm run dev
```

No secrets or API keys are required.

### Optional AI provider

BriefReady uses its rule engine when AI configuration is absent:

```powershell
$env:BRIEFREADY_AI_API_KEY="your-provider-key"
$env:BRIEFREADY_AI_BASE_URL="https://your-openai-compatible-provider.example/v1"
$env:BRIEFREADY_AI_MODEL="your-model-name"
$env:BRIEFREADY_AI_TIMEOUT="12"
```

The key remains server-side. AI output is accepted only for findings whose source quotation exists in the original request.

## Round 3 features

- Persistent SQLite project storage
- Optional OpenAI-compatible semantic analysis with rule-engine fallback
- Evidence verification and conflict/dependency detection
- Client clarification responses, status changes and history
- Accepted-response reanalysis
- Scope validation and issue resolution
- Project version snapshots
- Semantic version comparison and change-impact reports

## Final verification

- Backend suite: 28 tests
- Frontend Vitest suite: 8 tests
- Playwright suite: 4 workflows
- Production frontend build
- SQLite project and version persistence after backend restart
- Production dependency audit

## Known limitations

- The engine is rule-based rather than AI-generated and does not understand every domain.
- Complex or implied requirements should be reviewed manually.
- Findings are evidence-linked only when source text can be matched safely.
- Data is not persisted and a browser refresh clears the draft.

## Future improvements

- Optional user-selected locale and language support
- Better named-entity and feature extraction
- PDF and document export
- Configurable team templates
- Optional local encrypted persistence
