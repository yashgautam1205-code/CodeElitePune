# BriefReady Round 3 Engineering Report

## 1. Repository audit findings

The existing application had a complete Round 2 frontend and rule-based FastAPI analysis engine, but no persistent project storage, clarification workflow, version history, scope validation or change comparison. The audit preserved the existing API, analysis output and UI identity.

## 2. Architecture changes

- Added SQLite persistence using Python standard-library `sqlite3`.
- Added a provider abstraction for optional OpenAI-compatible semantic analysis.
- Kept the rule engine as the deterministic fallback.
- Added `Round3Service` for evidence merging, conflict/dependency detection, scope validation and version comparison.
- Added frontend screens for clarification, scope validation and version history.

## 3. Files created

- `backend/app/persistence.py`
- `backend/app/services/ai_provider.py`
- `backend/app/services/round3_service.py`
- `ROUND3_ENGINEERING_REPORT.md`

## 4. Files modified

- Backend request schemas, API routes and main application configuration
- Backend analysis tests
- Frontend API service, navigation, types and application components
- Frontend styling
- Playwright workflow tests
- README documentation

## 5. Database changes

SQLite creates and maintains:

- Projects
- Clarification questions
- Clarification responses
- Clarification history
- Scope issues
- Project versions
- Change comparisons

The default database is `backend/briefready.db`. The location can be overridden with `BRIEFREADY_DATABASE`.

## 6. New API endpoints

- `POST /api/projects`
- `GET /api/projects/{project_id}`
- `POST /api/projects/{project_id}/reanalyze`
- `GET /api/projects/{project_id}/clarifications`
- `POST /api/projects/{project_id}/clarifications/{question_id}/responses`
- `PATCH /api/projects/{project_id}/clarifications/{question_id}`
- `GET /api/projects/{project_id}/clarifications/history`
- `POST /api/projects/{project_id}/scope/validate`
- `GET /api/projects/{project_id}/scope/issues`
- `PATCH /api/projects/{project_id}/scope/issues/{issue_id}`
- `POST /api/projects/{project_id}/versions`
- `GET /api/projects/{project_id}/versions`
- `GET /api/projects/{project_id}/versions/{version_id}`
- `POST /api/projects/{project_id}/versions/compare`

Existing `/api/health` and `/api/analyse` remain available.

## 7. AI integration details

The optional provider uses an OpenAI-compatible `/chat/completions` endpoint. It requires server-side environment variables. AI output is validated as JSON and AI-confirmed requirements are retained only when their exact source quotation exists in the original request. Provider failure or malformed output falls back deterministically to the rule engine.

## 8. Improvement implementations

### Improvement 1 — Semantic and context-aware analysis

- Optional hybrid AI/provider analysis
- Deterministic rule-engine fallback
- Evidence-quote verification
- Deadline conflict detection
- Feature-negation conflict detection
- Basic requirement dependency detection
- Existing and new classifications remain visible to users

### Improvement 2 — Client clarification

- Persistent question and response records
- Priority grouping
- Response editing via new submissions
- Awaiting, Answered, Accepted, Rejected and Needs Follow-up states
- Internal notes
- Chronological clarification history
- Accepted-response reanalysis
- Internal notes are never treated as client responses

### Improvement 3 — Scope validation and version comparison

- Persistent project snapshots
- Scope issue severity and resolution
- Missing, unclear, deadline and acceptance validation
- Version history
- Semantic requirement comparison
- Added, modified, removed, unchanged and unresolved classifications
- Change-impact findings
- Budget/timeline impact explicitly reports that it cannot be quantified

## 9. Frontend changes

Added working sidebar routes and screens for:

- Client Clarification
- Scope Validation
- Version History

The existing analysis workflow stores its project ID and passes it into revised analyses so versions remain connected to the same project.

## 10. Testing results

- Backend: **30 passed, 0 failed**
- Frontend Vitest: **8 passed, 0 failed**
- Playwright: **4 passed, 0 failed**
- Production frontend build: **Passed**
- Live health endpoint: **Passed**

## 11. Environment variables

- `BRIEFREADY_DATABASE`
- `BRIEFREADY_CORS_ORIGINS`
- `VITE_API_BASE_URL`
- `BRIEFREADY_AI_API_KEY`
- `BRIEFREADY_AI_BASE_URL`
- `BRIEFREADY_AI_MODEL`
- `BRIEFREADY_AI_TIMEOUT`

## 12. Run commands

Backend:

```powershell
cd C:\CodeElitePune\BriefReady\backend
& C:\CodeElitePune\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --port 8000
```

Frontend:

```powershell
cd C:\CodeElitePune\BriefReady\frontend
npm run dev
```

Open `http://127.0.0.1:5173`.

## 13. Known limitations

- Semantic comparison uses normalized text similarity and does not equal a full domain knowledge model.
- Change impact is deliberately qualitative and never estimates cost or schedule without explicit data.
- AI semantic results require an externally configured provider.
- Clarification response-to-requirement mapping is recorded and reviewable; automatic mapping is conservative.
- SQLite is suitable for the local MVP and must be replaced or managed externally for high-concurrency deployment.
