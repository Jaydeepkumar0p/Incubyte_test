# EventHub — Event Ticket Booking System

Full-stack implementation of the Incubyte TDD Kata: Event Ticket Booking System. EventHub allows users to discover upcoming events, book tickets and manage their reservations. Administrators can manage events and seat availability.

The application uses a monolithic architecture: FastAPI serves both the REST API and the React single-page application, with MongoDB for persistent storage. No separate Node.js build or frontend server is required.

## Live demo

**Application:** [EventHub Live Demo](https://incubyte-test.onrender.com/)

**API documentation:** [Swagger UI](https://incubyte-test.onrender.com/docs)

### Demo admin account

| Field | Value |
|---|---|
| Email | `admin@example.com` |
| Password | `12345678` |
| Role | Administrator |

These are shared assessment-only credentials for an isolated demo environment. Regular users can register their own accounts. The admin account must already exist; `ADMIN_EMAILS` alone does not create it. Render may take time to wake after inactivity.

## Technology stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| Database | MongoDB, PyMongo |
| Frontend | HTML5, CSS3, React 18, htm, Tailwind CSS (CDN) |
| Authentication | PyJWT, HTTP-only cookies, hashlib.scrypt |
| Testing | pytest, mongomock, httpx |
| Deployment | Render, MongoDB Atlas |

## Features

- User registration, login and logout with JWT authentication.
- Upcoming events dashboard with filters for name, venue, category, date and price.
- Ticket quantity selection and live total price; booking disabled for sold-out or started events.
- Personal booking history and eligible booking cancellation.
- Admin-only event creation, editing, deletion and seat additions.
- Persistent event, user and booking records in MongoDB.

## Application screenshots

### Login page

![Login page](screenshots/login.webp)

### Administrator dashboard

![Admin dashboard](screenshots/admin-dashboard.webp)

The Manage navigation item is available to administrators.

### User dashboard

![User dashboard](screenshots/user-dashboard.webp)

Regular users can access Events and My bookings without the admin Manage tab. These screenshots show the empty-state dashboard before events have been added.

<!-- Add screenshots of registration, populated events, ticket booking, My bookings and the admin Manage form after capturing them. -->

## Architecture

The project follows an MVC-inspired layered structure with separate routes, controllers, services and persistence logic.

```text
main.py                  Application entry point, routers and static serving
static/                  React SPA (index.html and app.js)
src/
  config.py              Environment configuration
  errors.py              Business errors and HTTP status mapping
  data/db.py             MongoDB client, collections and indexes
  models/                Request schemas and response serializers
  routes/                REST endpoints and authentication dependencies
  controllers/           Request orchestration
  services/              Authentication, events, bookings and business rules
  middleware/auth.py     Current-user and admin authorization dependencies
tests/                   Automated tests
prompts/                 AI conversation history
requirements.txt         Runtime dependencies
pytest.ini               Test configuration
render.yaml              Deployment configuration
```

Request flow: `Route → Controller → Service → MongoDB`.

Pure business rules are isolated in `services/rules.py` so they can be tested independently of the database.

## Local setup

Prerequisites: Python 3.11+, Git, a running MongoDB instance or MongoDB Atlas cluster, and internet access for frontend CDN assets.

Clone the repository and open its root directory:

```bash
git clone https://github.com/Jaydeepkumar0p/Incubyte_test.git
cd Incubyte_test
```

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Environment configuration

Create a `.env` file in the project root using the settings below. Replace placeholders with your own values. Never commit credentials or the `.env` file.

```dotenv
MONGODB_URI=mongodb://localhost:27017/
SECRET_KEY=REPLACE_WITH_A_RANDOM_SECRET_AT_LEAST_32_CHARACTERS
ADMIN_EMAILS=admin@example.com
```

For Atlas, replace `MONGODB_URI` with your Atlas connection string. Generate a secret using:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### Start the backend and frontend

```bash
python -m uvicorn main:app --reload
```

| Resource | URL |
|---|---|
| Web application | http://127.0.0.1:8000/ |
| Swagger API documentation | http://127.0.0.1:8000/docs |
| Health check | http://127.0.0.1:8000/health |

The frontend is served by FastAPI automatically. Register with an email listed in `ADMIN_EMAILS` to access administrator features. Use a password meeting the configured validation rules (the original design specifies at least eight characters). Add a future event through Manage, then use a regular account to test booking and cancellation.

## REST API

| Method | Endpoint | Access |
|---|---|---|
| POST | `/api/auth/register` | Public |
| POST | `/api/auth/login` | Public |
| POST | `/api/auth/logout` | Public |
| GET | `/api/auth/me` | Authenticated |
| POST | `/api/events` | Admin |
| GET | `/api/events` | Authenticated |
| GET | `/api/events/search` | Authenticated |
| GET | `/api/events/{id}` | Authenticated |
| PUT | `/api/events/{id}` | Admin |
| DELETE | `/api/events/{id}` | Admin |
| POST | `/api/events/{id}/book` | Authenticated |
| POST | `/api/events/{id}/add-seats` | Admin |
| GET | `/api/bookings/me` | Authenticated |
| POST | `/api/bookings/{id}/cancel` | Booking owner |

Search parameters: `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, `max_price`.

Booking request: `{"tickets": 2}`. Add-seats request: `{"seats": 50}`.

## Business rules

- Each event has an ID, unique case-insensitive event code, name, venue, category, date/time, ticket price and available seats.
- Duplicate event codes are rejected on creation and update.
- Ticket quantities must be whole numbers of at least one and cannot exceed available seats. Invalid requests leave availability unchanged.
- Started or past events cannot be booked.
- Successful bookings store the user, event, ticket quantity, total price at booking time, booking timestamp and status.
- Only the booking owner may cancel before the event starts. Cancellation restores seats and changes the status to cancelled; repeated cancellation is rejected.

## Security and data integrity

- HS256 JWT with pinned algorithm and required `sub`, `iat`, `exp`, `iss` and `jti` claims; 30-minute expiry.
- Environment-provided signing secret of at least 32 characters.
- HTTP-only, SameSite=Lax cookies; Secure cookie configuration should be enabled for HTTPS deployment and compatible with local HTTP during development.
- Salted scrypt password hashing with constant-time comparison and password length validation.
- Uniform login errors for unknown emails and incorrect passwords, with a dummy hash check.
- Roles retrieved from the database rather than trusted from JWT claims.
- Atomic MongoDB seat reservation using `find_one_and_update` to prevent overselling.
- Escaped search text and React text escaping.

These are implementation design choices; mock-based tests do not independently establish production concurrency or security guarantees.

## Testing and TDD

The intended development cycle is Red → Green → Refactor: write a failing test for a requirement, implement the smallest change to pass it, then improve the code while keeping tests green. The actual development sequence is represented by the repository's Git history; a passing suite alone does not prove test-first development.

Install test dependencies and run:

```bash
python -m pip install pytest mongomock httpx
python -m pytest -v
```

API tests use `mongomock` configured by `tests/conftest.py`, while the running application uses persistent MongoDB.

### Test report — 13 December 2026

| Item | Observed result |
|---|---|
| Python | 3.14.3 |
| pytest | 9.2.0 |
| Tests collected | 70 |
| Tests passed | 70 |
| Tests failed | 0 |
| Pass rate | 100% |
| Warnings | 1 |
| Execution time | 10.39 seconds |

Test coverage areas include registration, duplicate emails, login cookies, authentication, admin authorization, event CRUD, search filters, seat additions, invalid ticket counts, sold-out and past events, booking ownership, cancellation, price calculations, password hashing and invalid JWT rejection.

![Test execution — start](screenshots/tests-start.webp)

![Test execution — completion](screenshots/tests-end.webp)

Final pytest output:

```text
70 passed, 1 warning in 10.39s
```

The warning is a Starlette TestClient deprecation warning related to httpx. No tests failed. The 100% pass rate is not a code coverage measurement; no coverage percentage is claimed.

## Deployment on Render

1. Create a MongoDB Atlas cluster and database user. Configure network access for the deployment (restrict access where feasible; if using `0.0.0.0/0`, use strong credentials and least-privilege database access).
2. Push the project to a fresh GitHub repository.
3. In Render, choose New → Blueprint and select the repository containing `render.yaml`.
4. Configure `MONGODB_URI`, `ADMIN_EMAILS` and the generated `SECRET_KEY` as environment variables.
5. Open the deployed URL and verify `/health`, authentication, event management and booking flows.

Free-tier services may take time to wake after inactivity. Live application: https://incubyte-test.onrender.com/

## My AI Usage

**Tools used:** Claude (Anthropic) and ChatGPT (OpenAI).

**How I used them:** Claude assisted with translating the assessment brief into a layered FastAPI architecture, drafting JWT/cookie authentication from my starting snippet, generating booking and cancellation tests, building the React frontend and preparing Render configuration. ChatGPT assisted with restructuring this README against the assessment requirements and documenting the supplied screenshots and test evidence.

**Manual work and reflection:** <!-- Replace this comment with your own account of the changes you made, suggestions you rejected, debugging and verification you performed, and how AI affected your speed and code quality. -->

The supplied local screenshots document application execution and automated test progress. AI-generated suggestions still require human review, particularly around authentication, booking consistency and edge cases.

**Conversation history:** Place every assessment-related AI session in `prompts/` exactly as exported, or provide public share links there. Do not summarize or edit transcripts except for permitted redactions of credentials, personal information and local paths. Include the ChatGPT session used for this README. Add any other AI tools actually used.

**Co-authorship:** Include the appropriate AI co-author trailer in every AI-assisted commit. For example, for this README update:

```text
docs: document EventHub setup, screenshots and test evidence

Co-authored-by: ChatGPT <AI@users.noreply.github.com>
```

## Submission checklist

- [ ] Fresh repository with first commit after assessment receipt.
- [ ] Genuine Red-Green-Refactor history and descriptive commits.
- [ ] AI co-author trailers on applicable commits.
- [ ] All AI conversation exports or share links in `prompts/`.
- [ ] Personal AI reflection completed.
- [x] Exact final pytest summary recorded.
- [ ] Additional screenshots of populated events, booking history and admin management.
- [ ] Verify local setup from a clean clone and confirm `.env` is excluded.
- [ ] Public repository link or verified Git bundle submitted.
- [x] Live deployment URL provided.
- [ ] Verify deployed admin login and booking flows.

For private submission, commit all work and run:

```bash
git bundle create Jaydeep-Kumar.bundle --all
git bundle verify Jaydeep-Kumar.bundle
```

Submit the verified bundle through the assessment submission form, or submit the public GitHub repository URL.

## Live Application Screenshots

### Events Dashboard
![Events Dashboard](screenshots/events.png)

### Admin Event Management
![Admin Management](screenshots/manage.png)

### My Bookings
![My Bookings](screenshots/my-bookings.png)

