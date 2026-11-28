# QuerySense AI — Working Phase 1 Backend (NO database yet)

This is a **runnable Flask REST backend**, built to match the six API routes from your QuerySense Supabase starter pack. It uses a temporary **in-memory repository**, so the database developer can integrate Supabase later without changing the public endpoint names or JSON shapes.

**What works today:**
- `GET /health` — health check
- `POST /api/auth/login` — seed demo accounts, password hashes, JWT tokens
- `POST /api/tickets` — validate a customer query, call classifier, create ticket
- `GET /api/tickets` — customer only sees own tickets; admin sees all
- `GET /api/tickets/<id>` — owner/admin read with 404 for unauthorized access
- `PATCH /api/admin/tickets/<id>` — admin-only status and category corrections, immutable original prediction, audit history

**Limitations that must not be hidden:**
- All data (including tickets and history) **disappears after server restart**. Do not use this storage for production/customer data.
- With `CLASSIFIER_MODE=mock`, classification returns **the first configured label** and `model_version=mock-development`. **This is a placeholder, not an NLP prediction or an accuracy claim.**
- The supplied college requirements still need the actual TF-IDF + ML model, training evaluation, interface and final report.
- Login is development-only, with accounts created from `.env`. There is no signup, password reset, throttling or durable identity system. Do not deploy this as an internet-facing application.

## Step 1 — Open project in VS Code on Windows

Unzip this folder. Open the **QuerySense_Backend_NoDB** folder in VS Code. Open VS Code -> Terminal -> New Terminal (PowerShell).

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If activation is blocked by PowerShell execution policy, run the virtualenv Python directly: `.venv\Scripts\python.exe -m pip install -r requirements.txt` and `.venv\Scripts\python.exe run.py`.

## Step 2 — Configure `.env`

Edit `.env` and replace `JWT_SECRET_KEY` with a unique random secret of **32+ characters**, and replace `DEV_CUSTOMER_PASSWORD` and `DEV_ADMIN_PASSWORD` with two separate development-only passwords (minimum 12 characters each). Leave `CLASSIFIER_MODE=mock` until the real NLP model is delivered.

To generate a secret in VS Code terminal:

```powershell
py -c "import secrets; print(secrets.token_urlsafe(48))"
```

**Never upload your `.env` or real secrets to GitHub.** This file is excluded by `.gitignore`.

## Step 3 — Run the backend

```powershell
python run.py
```

Visit `http://127.0.0.1:5000/health` in browser. Expected:

```json
{"status":"ok"}
```

## Step 4 — Call API in VS Code PowerShell (example)

Set the passwords below to match your `.env` values. These are examples; don't paste real credentials into screenshots.

```powershell
$body = @{email='customer@example.test'; password='YOUR_CUSTOMER_PASSWORD'} | ConvertTo-Json
$login = Invoke-RestMethod -Uri http://127.0.0.1:5000/api/auth/login -Method Post -ContentType 'application/json' -Body $body
$headers = @{Authorization = "Bearer $($login.access_token)"}
$new = @{subject='Payment pending'; description='Money deducted but order is pending'} | ConvertTo-Json
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/tickets -Method Post -Headers $headers -ContentType 'application/json' -Body $new
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/tickets -Method Get -Headers $headers
```

For admin operations, log in using `admin@example.test` and the admin development password and send a PATCH request with `{ "status": "In Progress" }` or `{ "final_category": "Billing" }`.

## Step 5 — Run automated tests

Stop server with `Ctrl+C`, then:

```powershell
python -m pytest -q
```

The tests do not require Supabase, frontend, or a trained NLP model. They use Flask's test client and a fresh in-memory repository in each test.

## How your database teammate integrates Supabase later

**Do not rewrite `app/routes.py` or the frontend calls.** Replace the repository passed to `create_app()`:

1. Implement `SupabaseRepository` with the same methods in `app/repositories/base.py`, using SQLAlchemy with Supabase PostgreSQL as described in the supplied SQL migration and roadmap.
2. Ensure `create_ticket` inserts the ticket and a prediction row in one **database transaction**; `admin_update` changes the ticket and inserts `ticket_history` in one transaction.
3. Enforce owner/admin filtering on the server. Do not rely on elevated DB credentials or RLS to automatically filter queries.
4. Change app factory configuration to load the persistent repo from `DATABASE_URL` in a **server-only** environment file.
5. Re-run the existing API tests against a separate test database; add rollback and persistence-across-restart tests.

**Database schema is not changed by this repo**. `future_supabase/202611270001_initial_querysense.sql` is copied from your updated starter pack to help your database developer review it.

## NLP teammate's handoff

In `CLASSIFIER_MODE=real`, provide a *trusted* `category_pipeline.joblib` containing TF-IDF and the trained classifier pipeline, install `joblib` and the matching `scikit-learn` version, and set `CLASSIFIER_PATH` and `MODEL_VERSION`. The implementation calls `pipeline.predict([subject + ' ' + description])[0]`. **Confirm that exact preprocessing contract and label names with the NLP teammate**. Never load a downloaded/untrusted pickle/joblib file.

The backend is ready for later integration, but it is **not a completed ML system or Supabase-connected backend** yet.

## Reference docs

- `docs/api_contract.yaml`: original six-route API specification (unchanged)
- `docs/model_contract.md`: model handoff requirements
- `future_supabase/202611270001_initial_querysense.sql`: Supabase DB schema supplied in the earlier updated pack
- Flask testing: https://flask.palletsprojects.com/en/stable/testing/
- Flask app factories: https://flask.palletsprojects.com/en/stable/patterns/appfactories/
