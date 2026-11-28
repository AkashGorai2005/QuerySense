# QuerySense AI — PROJECT COMPASS (v1.0, 27 Nov 2026)

This file is our **source of truth**. Read it before changing code or suggesting new features.

## 1. Fixed project goal
Build a Customer Query Category Classification System using NLP. A customer submits a text query; an NLP classifier assigns a predefined category. Users can view permitted tickets and administrators can update ticket status or correct the final category. The college milestone also requires a labelled dataset, preprocessing, TF-IDF, suitable classifier, accuracy/precision/recall/F1 evaluation, interface, testing, and final documentation.

## 2. Developer responsibility and sequence
- **Current owner:** Flask backend development, API design, validation, JWT role checks, ticket service, model adapter, automated tests, API documentation.
- **Database teammate (later):** Supabase-hosted PostgreSQL connection, migrations, persistence and transactional repository. Backend developer will help review and integrate.
- **NLP teammate:** deliver trusted trained TF-IDF + classifier pipeline, labels, version, evaluation and preprocessing contract.
- **Frontend teammate:** UI that sends and receives requests conforming to the API contract.
- **IMPORTANT:** Finish the backend against an in-memory repository FIRST. Do not make Supabase a dependency of API routes, tests, or starting the Flask app. Then replace the repository with a Supabase implementation later.

## 3. Frozen Phase 1 REST contract
The definitive details (schemas, JSON types, response codes) are in `docs/api_contract.yaml`. Preserve these six paths and methods unless a documented team decision approves a revision.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Server health |
| POST | `/api/auth/login` | Development login, JWT |
| POST | `/api/tickets` | Submit ticket and predict category |
| GET | `/api/tickets` | List visible tickets |
| GET | `/api/tickets/{id}` | Read one visible ticket |
| PATCH | `/api/admin/tickets/{id}` | Admin status / category correction |

Default statuses: `Open`, `In Progress`, `Resolved`. Provisional categories: `Billing`, `Technical Support`, `Account Management`, `Product Information`, `Service Issues`. **These category labels are not final until the NLP teammate approves them.**

## 4. Architecture that protects later database integration
```
Frontend --> Flask Routes --> Services --> Repository Interface
                                 |                |
                                 v                +--> MemoryRepository (NOW)
                         ClassifierService         +--> SupabaseRepository (LATER)
                          mock --> real ML
```
Keep SQL and Supabase credentials OUT of Flask route handlers. Implement the persistent data adapter to satisfy `app/repositories/base.py`.

## 5. Non-negotiable guardrails
1. Do not claim the mock returns real NLP predictions. Currently it returns the first configured category only.
2. Do not claim any tests pass until they have actually been run and their result recorded.
3. Do not add features outside the milestone (chatbots, payment integrations, embeddings, analytics dashboards, etc.) without explicit scope change.
4. Do not change endpoint names, request/response fields, category labels, or JWT behavior silently. Record and obtain agreement for breaking changes.
5. Never paste `.env` secrets in chats, screenshots or commits. Demo login is **not production security**.
6. Every implementation step ends with: code diff, local run command, expected output, test result, and next step.
7. Git commit after each verified small milestone. Keep `PROJECT_COMPASS.md` and `PROGRESS_LOG.md` current.
8. No database now means no persistence on restart. Do not pretend data is saved permanently.

## 6. Completion gates
- **Gate A: Local application starts.** Clean Windows venv install; `/health` returns `200` with `{"status":"ok"}`.
- **Gate B: Auth and ticket operations.** Working JWT login, creation, listing, owner isolation, admin correction, validation and error responses; tests pass.
- **Gate C: Model integration.** Real trusted pipeline returns one of five agreed labels; evaluation supplied by model teammate; model errors handled without persisting failed ticket.
- **Gate D: Supabase.** The adapter passes all API regression tests plus persistence-after-restart, foreign-key/transactional/audit and authorization checks against a separate test database.
- **Gate E: Team integration.** Frontend uses exact API contract; repeatable demo and documentation.

## 7. Approved current scope and known limitations
The no-DB starter includes Flask code and automated test definitions, but no claim of successful execution in every environment. Development-only JWT users are seeded from private `.env` settings. Memory storage is volatile. Real NLP is not delivered. Supabase is not connected.

## 8. Change protocol (use for every new feature)
Before a change, write: `Why needed | Files affected | API breaking? | Tests needed | Team approval?`.
Afterwards, write: `What changed | Tests run & results | Limitations | Next smallest task`.
Update `PROGRESS_LOG.md` with dated factual status; never mark untested work as DONE.
