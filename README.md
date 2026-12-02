
# QuerySense AI — Phase 1 Backend

## Customer Query Category Classification System using NLP

QuerySense AI is a customer support query classification
and ticket management system.

The backend is built using Flask, JWT authentication,
SQLAlchemy, and Supabase PostgreSQL.

The application supports both temporary in-memory storage
and persistent Supabase database storage through a common
repository abstraction.

The core backend is implemented and tested. Integration
with the trained NLP model and web frontend is pending.

---

## 1. Current Development Status

| Component | Status |
|---|---|
| Flask REST API | Completed |
| Supabase PostgreSQL integration | Verified |
| Customer authentication | Verified |
| Administrator authentication | Verified |
| Ticket creation and retrieval | Verified |
| Persistent database storage | Verified |
| Administrator ticket updates | Verified |
| Ticket audit history | Verified |
| Customer data isolation | Verified |
| Automated backend tests | 14 passed |
| OpenAPI specification | Validated |
| Frontend handoff | Shared |
| Trained NLP integration | Pending |
| Frontend integration | Pending |
| Production deployment | Pending |

The latest regression suite contains 14 passing tests:
11 original API tests, two Supabase integration tests,
and one unexpected error-handling test.

---

## 2. Technology Stack

- Python 3.13 development environment
- Flask
- Flask-JWT-Extended
- Werkzeug password hashing
- SQLAlchemy
- psycopg
- Supabase PostgreSQL
- pytest
- python-dotenv
- OpenAPI 3.0.3

The trained NLP component will be integrated after
its model artifact, preprocessing, dependency versions,
and classification labels are finalized.

---

## 3. Project Structure

    QuerySense_Backend_NoDB/
    |
    |-- app/
    |   |-- __init__.py
    |   |-- routes.py
    |   |-- errors.py
    |   |
    |   |-- repositories/
    |   |   |-- __init__.py
    |   |   |-- base.py
    |   |   |-- memory.py
    |   |   |-- supabase.py
    |   |
    |   |-- services/
    |       |-- __init__.py
    |       |-- classifier.py
    |
    |-- tests/
    |   |-- conftest.py
    |   |-- test_api.py
    |   |-- test_error_handling.py
    |   |-- test_supabase_integration.py
    |   |-- test_supabase_security.py
    |
    |-- docs/
    |   |-- api_contract.yaml
    |   |-- model_contract.md
    |   |-- QuerySense_Phase1.postman_collection.json
    |
    |-- future_supabase/
    |   |-- 202611270001_initial_querysense.sql
    |
    |-- .env.example
    |-- .gitignore
    |-- requirements.txt
    |-- run.py
    |-- README.md
    |-- PROGRESS_LOG.md
    |-- PROJECT_COMPASS.md
    |-- CONTINUE_WITH_CHATGPT.md

Local development utilities may also exist in the tools
directory. Some manual test utilities are not currently
included in the Git checkpoint.

The private .env file and virtual environment are excluded
from Git.

---

## 4. Local Development Setup

Open the backend project folder in VS Code.

Open a PowerShell terminal and create a virtual environment.

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a private environment file if one does not
already exist.

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Do not overwrite an existing working .env file.

If PowerShell blocks virtual environment activation,
use its Python executable directly.

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run.py
```

---

## 5. Environment Configuration

Use .env.example as the configuration template.

### JWT Authentication

Generate a secure random secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Place the generated value in JWT_SECRET_KEY inside
your private .env file.

The backend requires a secret containing at least
32 characters.

JWT access tokens expire after 3600 seconds.

### Storage Backend

Two storage modes are supported.

#### Memory Mode

```dotenv
STORAGE_BACKEND=memory
CLASSIFIER_MODE=mock
```

Memory mode is suitable for local development and
isolated API testing.

Configure development customer and administrator
email addresses and passwords in .env.

Passwords must contain at least 12 characters.

Data stored in memory mode is lost when the backend
process restarts.

#### Supabase Mode

```dotenv
STORAGE_BACKEND=supabase
CLASSIFIER_MODE=mock
DATABASE_URL=YOUR_PRIVATE_POSTGRESQL_CONNECTION_URL
```

DATABASE_URL must contain a valid SQLAlchemy
PostgreSQL connection URL using the psycopg driver.

Use the connection information from the authorized
Supabase project.

The database schema must already exist before using
Supabase storage.

Do not reapply the schema migration to an existing
database without reviewing it.

The Flask backend does not automatically create demo
accounts when using Supabase storage.

Supabase accounts must be provisioned separately
through an authorized backend development process.

### Security Requirements

Never commit or publicly share:

- The private .env file
- JWT signing secrets
- Supabase database passwords
- Private database connection URLs
- Customer or administrator passwords
- JWT access tokens

Only the Flask backend should connect directly to
PostgreSQL.

The browser frontend must communicate with Flask
through the documented REST API.

---

## 6. Start the Backend

Run:

```powershell
python run.py
```

Local backend address:

    http://127.0.0.1:5000

Health check:

    http://127.0.0.1:5000/health

Expected response:

```json
{
  "status": "ok"
}
```

The health endpoint confirms that the Flask
application is responding.

It does not independently verify database or
classifier availability.

The included Flask development server uses
127.0.0.1 with debug mode disabled.

It is not intended for internet-facing production
deployment.

---

## 7. REST API Endpoints

| Method | Endpoint | Access |
|---|---|---|
| GET | /health | Public |
| POST | /api/auth/login | Public |
| POST | /api/tickets | Customer |
| GET | /api/tickets | Customer or admin |
| GET | /api/tickets/{id} | Owner or admin |
| PATCH | /api/admin/tickets/{id} | Admin |

Protected endpoints require the following header:

    Authorization: Bearer <JWT_ACCESS_TOKEN>

The login endpoint returns an access token and
the authenticated account role.

Customer accounts can create and view their own
tickets.

Administrator accounts can review tickets and
update their statuses or final categories.

Customers cannot access another customer's tickets
through the tested retrieval endpoints.

See docs/api_contract.yaml for the full request,
response, and error specifications.

---

## 8. Ticket Creation Example

Endpoint:

    POST /api/tickets

Request:

```json
{
  "subject": "Payment issue",
  "description": "My payment was deducted twice."
}
```

Required authorization:

    Authorization: Bearer <CUSTOMER_JWT_TOKEN>

Successful response: HTTP 201

```json
{
  "ticket_id": 3,
  "predicted_category": "Billing",
  "final_category": null,
  "status": "Open",
  "model_version": "mock-development"
}
```

The ticket ID and category above are illustrative.

Validation requirements:

- Subject: 1 to 200 characters after trimming.
- Description: 1 to 5000 characters after trimming.
- Both fields must be nonblank strings.
- Unexpected JSON fields are rejected.

---

## 9. Administrator Operations

Endpoint:

    PATCH /api/admin/tickets/{id}

Administrator authentication is required.

Example request:

```json
{
  "status": "In Progress",
  "final_category": "Billing"
}
```

Supported ticket statuses:

- Open
- In Progress
- Resolved

The final category must match an allowed category
configured in the backend.

The original prediction is retained separately
from the administrator-assigned final category.

Administrator changes are recorded in ticket
history by the database repository.

No public ticket-history retrieval endpoint
currently exists.

---

## 10. Database Architecture

The backend uses an existing Supabase PostgreSQL
database containing four tables.

| Table | Purpose |
|---|---|
| users | Account identity, role and password hash |
| tickets | Customer queries and ticket status |
| predictions | Original predicted category and model version |
| ticket_history | Administrator change records |

The repository abstraction allows Flask routes to
use memory or Supabase storage without changing
the public API contract.

Database-backed ticket creation, retrieval,
persistence, administrator updates, audit history,
and customer isolation have been tested.

The backend is responsible for enforcing customer
ownership and administrator permissions.

Do not assume that elevated database credentials
automatically provide application-level authorization.

---

## 11. NLP Classification

The backend currently operates using a mock classifier.

Mock classification is a development placeholder,
not a trained NLP prediction or an accuracy claim.

The provisional backend categories are:

- Billing
- Technical Support
- Account Management
- Product Information
- Service Issues

The NLP teammate's initial trained model uses four
categories. The final category contract is pending.

The trained NLP integration must preserve the
existing ticket API response structure.

The backend sends combined subject and description
text to the classifier service.

The classifier service is expected to return:

- category
- model_version

Additional model information, such as confidence,
must not require an unapproved database or API change.

### NLP Handoff Requirements

Before enabling real-model inference, obtain:

- Trusted trained model artifact
- Exact preprocessing implementation
- Inference wrapper or equivalent prediction code
- Model metadata and version
- Final classification category labels
- Exact training dependency versions
- Evaluation report
- Sample predictions
- Automated inference tests

The saved model must be compatible with the
backend Python environment.

Never load an untrusted pickle or joblib artifact.

Keep CLASSIFIER_MODE=mock until the integration
has been implemented and tested successfully.

---

## 12. Automated Testing

### Local Tests

Run:

```powershell
python -m pytest -q
```

With Supabase integration tests disabled,
the expected result is:

    12 passed, 2 skipped

Local tests cover Flask API behavior, authentication,
permissions, validation, and error handling.

### Supabase Integration Tests

These tests require a working development database
and explicit activation.

Run:

```powershell
$env:RUN_SUPABASE_TESTS="1"
python -m pytest -v
Remove-Item Env:RUN_SUPABASE_TESTS
```

Latest verified full regression result:

    14 passed

The database integration tests create temporary
accounts and tickets, verify their behavior,
and clean up their temporary records.

Only run these tests against an authorized
development database.

Abrupt interruption may leave temporary records
that require manual cleanup.

Do not run development integration tests against
a production database.

---

## 13. OpenAPI Specification Validation

The API specification is stored at:

    docs/api_contract.yaml

Optional development validation tools:

```powershell
python -m pip install PyYAML openapi-spec-validator
```

Validate YAML syntax:

```powershell
python -c "import yaml; yaml.safe_load(open('docs/api_contract.yaml', encoding='utf-8')); print('YAML syntax valid')"
```

Validate the OpenAPI specification:

```powershell
python -m openapi_spec_validator docs/api_contract.yaml
```

The OpenAPI specification has passed structural
validation.

Structural validation does not replace runtime
API integration testing.

---

## 14. Frontend Integration

The frontend team has received a separate handoff
document containing the six API endpoints,
authentication rules, response examples,
and integration requirements.

The frontend must communicate with Flask rather
than directly accessing Supabase.

Frontend features supported by the current API:

- Customer login
- Administrator login
- Customer dashboard
- Ticket submission
- Ticket listing
- Ticket details
- Administrator ticket management

Browser CORS configuration remains pending until
the frontend development origin is confirmed.

The backend currently runs locally and has not
been deployed to a public API address.

---

## 15. Current Limitations

The following remain pending or are outside
the current implemented scope:

- Real NLP model integration
- Final category agreement
- Live frontend integration
- Browser CORS configuration
- Public account registration
- Password reset
- Login rate limiting
- JWT refresh and server-side token revocation
- Dedicated pagination and filtering endpoints
- Public ticket-history retrieval endpoint
- Production deployment and security validation

The current implementation is intended for
controlled academic project development.

It must not be treated as a production-ready
customer support service.

---

## 16. Git and Development Workflow

Keep all environment secrets outside the repository.

Review staged changes before committing.

Do not change API endpoints, request fields,
response fields, database schemas, or classification
labels without coordinating with the relevant teams.

Run regression tests after backend modifications.

Record completed and verified milestones in:

    PROGRESS_LOG.md

The Supabase integration checkpoint was committed
on the feature/supabase-integration branch.

Checkpoint commit:

    fe75e7a

Subsequent documentation and integration changes
should be committed separately.

---

## 17. Remaining Development Roadmap

1. Finalize the independent backend checkpoint.
2. Receive the final NLP handoff package.
3. Confirm classification category compatibility.
4. Integrate and test real NLP predictions.
5. Configure frontend connectivity.
6. Test complete customer and administrator workflows.
7. Run final backend and system regression tests.
8. Prepare deployment and final project documentation.

---

## 18. Reference Documentation

- docs/api_contract.yaml
- docs/model_contract.md
- PROGRESS_LOG.md
- PROJECT_COMPASS.md
- CONTINUE_WITH_CHATGPT.md
- future_supabase/202611270001_initial_querysense.sql

Official technical documentation:

- Flask: https://flask.palletsprojects.com/
- SQLAlchemy: https://docs.sqlalchemy.org/
- Supabase: https://supabase.com/docs
- Flask-JWT-Extended: https://flask-jwt-extended.readthedocs.io/
- scikit-learn: https://scikit-learn.org/stable/

---

## Final Status

The core QuerySense AI Flask and Supabase backend
has completed its development verification.

All 14 automated backend tests passed during the
latest full regression run.

The OpenAPI specification has also been validated.

The backend is ready for controlled frontend and
NLP integration, subject to the remaining
compatibility and configuration checks.

The complete QuerySense AI application is not yet
production-ready.
