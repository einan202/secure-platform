# PenguWave: Security Operations Portal

Portal for viewing security events and managing users. React + Vite frontend, FastAPI backend, PostgreSQL.
This is the proof of concept: see **Known gaps** before using it for anything real.

Related documents: [threats](THREATS.md), [decisions](docs/DECISIONS.md), [testing](docs/TESTING.md), [API contract](docs/api_contract.md).

## Run

Needs Docker, and `openssl` for the setup script.

```bash
./scripts/setup-env.sh          # creates .env with random secrets, once
docker compose up -d --build --wait
```

Open http://localhost:8088. The API is at http://localhost:3001.

| User | Password in `.env` | Sees |
|---|---|---|
| admin@penguwave.io | `SEED_ADMIN_PASSWORD` | all events, user management |
| analyst@penguwave.io | `SEED_ANALYST_PASSWORD` | own events |
| viewer@penguwave.io | `SEED_VIEWER_PASSWORD` | own events |

Stop with `docker compose down`. Add `-v` to also delete the database; seed passwords and `POSTGRES_PASSWORD` only take effect on an empty database.

For frontend development with reload: `npm install && npm run dev` (http://localhost:5173), with the containers running.

## Authentication
- Login checks the Argon2id hash and returns a JWT (HS256, 30 minutes), kept in `localStorage`.
- The user is reloaded on every request, so disabling, deleting or demoting an account applies at once.
- Logout and disabling raise the user's token version, which rejects earlier tokens.
- Every failed login gets the same message, and is logged without the password.
- Failed logins are limited, see Rate limits.
- A user created by an admin gets a temporary password and must set their own strong one at first login. Until then the API answers 403 to everything except me, logout and the change itself.
- The API and the frontend send security headers, including a Content-Security-Policy.

## Authorization
Enforced by the API. Hidden links and guarded routes in the frontend are only for usability.
- `/api/users` requires the admin role.
- Event queries filter by owner in the database. Another user's event returns 404.
- Admins cannot delete, disable or demote themselves.

## Roles and permissions

| Capability | Admin | Analyst | Viewer |
|---|---|---|---|
| View events | All | Own only | Own only |
| Open details, search, filter | Yes | Yes | Yes |
| See IP addresses | Yes | Yes | **No** |
| See raw event data | Yes | Yes | **No** |
| Download events (JSON) | Yes | Yes | **No** |
| Manage users (list, add, role, enable/disable, delete) | Yes | **No** | **No** |
| Log in, log out, change own password | Yes | Yes | Yes |

How each restriction is enforced:

- **Own events only** and **user management:** by the API (404 for another user's event, 403 for user routes).
- **IP addresses:** by the API. A viewer's events have no `assetIp` or `sourceIp`, and addresses inside text read `[IP hidden]`.
- **Raw event data and download:** by the frontend only. A viewer can still read their own events from the API, which contain no IP addresses.
- Admins cannot delete, disable or change the role of their own account.

## Rate limits

| Limit | Where | Value | Answer |
|---|---|---|---|
| Failed logins per address and email | API | 5 in 5 minutes; a success resets it | 429, `Retry-After` |
| Failed logins per address, any email | API | 30 in 5 minutes; successes do not count | 429, `Retry-After` |
| All API requests per address | nginx | 120 a minute (2 a second), bursts of 40 | 429, `Retry-After` |

Login values come from `LOGIN_*` in `.env`; the nginx values are in `nginx.conf.template`.

To check the limits without blocking your own browser: `./scripts/check-rate-limits.sh`.
It sends its requests from inside the backend container, which is counted as a different address.
To clear all counts: `docker compose restart backend frontend`.

## Differences from the API contract
- Events include `userId`.
- A viewer's events have no `assetIp` or `sourceIp`, and IPs inside text read `[IP hidden]`.
- Added `GET /api/health`.
- Added `POST /api/auth/change-password`; login and me include `mustChangePassword` only while it is true.

## Known gaps
- The login limits are held in memory (one API process), and a restart clears them.
- With Docker Desktop, every browser on this machine appears as one address, so they share the limits.
- The token is readable by scripts (`localStorage`); session cookies are the next step.
- No TLS, so no HSTS.
- Admins and analysts see IP addresses as stored. Replacing them with server names (see THREATS.md) is a planned improvement.
- `data/mock_events.json` contains the real IPs, so keep the repository private.
## Production deployment (not performed)
Serve frontend and API from one origin behind TLS with HSTS and security headers, do not publish the API port, keep secrets in a secret manager or Docker secrets, give the API a database account with only the rights it needs, back up the database, share the rate limit between instances, and send security logs somewhere that can alert.
