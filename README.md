# EventHub: Event Ticket Booking System

A light, monolithic full-stack app: **FastAPI + MongoDB** backend (MVC layout, cookie-based JWT auth) and a **React + Tailwind** single-page frontend served by the same process. One service, one deploy, no Node build step.

## Dependencies (kept minimal)

| Runtime (4) | Why |
|---|---|
| `fastapi` | web framework (brings pydantic and starlette) |
| `uvicorn` | server |
| `pymongo[srv]` | MongoDB driver (`srv` is needed for Atlas `mongodb+srv://` URIs) |
| `PyJWT` | signing and verifying tokens |

Tests only (install separately): `pip install pytest mongomock httpx`.
Frontend: React 18, htm and Tailwind are loaded from CDNs in `static/index.html`, so there is nothing to install or build.
Password hashing uses Python's built-in `hashlib.scrypt`, so there is no bcrypt dependency.

## Architecture (MVC)

```
main.py                  FastAPI app: routers, error handler, serves static/
static/                  V: React SPA (index.html + app.js)
src/
  config.py              environment settings (fails fast on a weak SECRET_KEY)
  errors.py              AppError (business-rule failures -> HTTP status)
  data/db.py             MongoDB client, collections, unique indexes
  models/                M: request schemas (validation) + response serialisers
  routes/                URL -> controller wiring, auth dependencies
  controllers/           C: validated input -> services -> response
  services/              business logic: auth (hash + JWT), rules, events, bookings
  middleware/auth.py     get_active_user (JWT cookie -> user), require_admin
tests/                   pytest suite
```

Request flow: `route -> controller -> service -> database`. Pure business rules live in `services/rules.py` and are unit tested without a database.

## Security design

| Concern | Choice |
|---|---|
| Token | JWT **HS256**, algorithm pinned in code, so `alg: none` and algorithm-confusion tokens are rejected |
| Claims | `sub`, `iat`, `exp` (30 min), `iss`, `jti`; all required on decode |
| Secret | `SECRET_KEY` from the environment; the app will not start if it is shorter than 32 characters |
| Transport | Token in an **httpOnly**, `SameSite=Lax`, `Secure` cookie; JavaScript can never read it |
| Passwords | Salted scrypt, constant-time compare, 8 to 128 characters |
| Login errors | Same message for unknown email and wrong password, with a dummy hash check to even out timing |
| Roles | Read from the database on every request, never trusted from the token |
| Overselling | Seats reserved by one atomic `find_one_and_update`, so concurrent bookings cannot oversell |
| Search | User text is `re.escape`d, so it cannot be used as a regex |
| UI | React escapes all rendered text |

## Run locally

Requirements: Python 3.11+ and a running MongoDB (local or Atlas).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# edit .env: set MONGODB_URI (if using Atlas) and ADMIN_EMAILS (your email)

uvicorn main:app --reload
```

- App: http://localhost:8000 (register with the email you put in `ADMIN_EMAILS` to get the admin "Manage" tab)
- API docs: http://localhost:8000/docs

The frontend loads React and Tailwind from CDNs, so the browser needs internet access.

## Features

- Register and log in; sessions use the httpOnly JWT cookie
- Dashboard of upcoming events with search by name, venue, category, date range and price range
- **Book** with a ticket-count chooser and live total; disabled when sold out or already started
- **My bookings** with a Cancel button where cancelling is still allowed
- **Admin** tab: add, edit and delete events, and add seats

## API

| Method | Path | Access |
|---|---|---|
| POST | `/api/auth/register`, `/api/auth/login`, `/api/auth/logout` | public |
| GET | `/api/auth/me` | logged in |
| POST | `/api/events` | admin |
| GET | `/api/events` (upcoming), `/api/events/search`, `/api/events/{id}` | logged in |
| PUT / DELETE | `/api/events/{id}` | admin |
| POST | `/api/events/{id}/add-seats` `{ "seats": 50 }` | admin |
| POST | `/api/events/{id}/book` `{ "tickets": 2 }` | logged in |
| GET | `/api/bookings/me` | logged in |
| POST | `/api/bookings/{id}/cancel` | booking owner |

Search params: `name`, `venue`, `category`, `date_from`, `date_to`, `min_price`, `max_price`.

Rules enforced: unique event code (case-insensitive), whole-number tickets of at least 1 and no more than the seats left, no booking of started events, price at time of booking stored on each booking, owner-only cancellation before the event starts, and no double cancellation (seats are returned exactly once).

## Tests

```bash
pip install pytest mongomock httpx
pytest -v
```

API tests run against `mongomock` (`MONGODB_URI=mongomock://`, set in `tests/conftest.py`), so no MongoDB server is needed.

**Test report:** _paste the output of the command above here before submitting._

**Screenshots:** _add screenshots of the login page, dashboard, My bookings and Manage page._

## Deploy on Render

1. Create a free cluster on **MongoDB Atlas**, add a database user, and under *Network Access* allow `0.0.0.0/0` (Render's free tier has no fixed IP). Copy the connection string.
2. Push this repo to GitHub.
3. In Render: **New > Blueprint**, select the repo (it reads `render.yaml`).
4. Set `MONGODB_URI` (your Atlas string) and `ADMIN_EMAILS` (your admin email) when prompted. `SECRET_KEY` is generated for you.
5. Open `https://<your-service>.onrender.com`. Health check: `/health`.

Free-tier services sleep after inactivity, so the first request can take a while.

## My AI Usage

_Edit this section so it is true to what you actually did. The assessment requires it._

- **Tools used:** Claude (Anthropic).
- **How I used them:** to turn the assessment brief into an MVC FastAPI structure, draft the JWT/cookie auth middleware from my own starting snippet, generate test cases for the booking and cancellation rules, build the React frontend, and write the Render config. _Add what you changed or rejected yourself._
- **Reflection:** _Your own view on how AI affected speed, quality and what you had to verify._
- **Chat history:** exported unedited in `prompts/`.

## Submission checklist

- [ ] Commit in Red-Green-Refactor order, adding `Co-authored-by:` trailers for AI-assisted commits
- [ ] Export your AI chat history, unedited, into `prompts/`
- [ ] Add screenshots and the pytest output above
- [ ] Fresh repository whose first commit is dated after you received the assessment
