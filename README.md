# PenguWave: Security Operations Portal

Portal for viewing security events and managing users. React + Vite frontend, FastAPI backend, PostgreSQL.
This is the proof of concept: see **Known gaps** before using it for anything real.

Related documents: [threats](THREATS.md), [decisions](docs/DECISIONS.md), [testing](docs/TESTING.md), [API contract](docs/api_contract.md).

## Run

Needs Docker, `openssl` for the setup script, and free ports 8088 and 3001 (changeable in `.env`).

```bash
./scripts/setup-env.sh          # creates .env with random secrets, database user and name, once
docker compose up -d --build --wait
```

Open http://localhost:8088. The API is at http://localhost:3001.

The events in `data/mock_events.json` are loaded into the database at first start. Serving them from the database, as a real system would, lets queries filter by owner and keeps events linked to user accounts. As a result, later edits to the file have no effect until the database is deleted (`docker compose down -v`).

| User | Password in `.env` | Sees |
|---|---|---|
| admin@penguwave.io | `SEED_ADMIN_PASSWORD` | all events, user management |
| analyst@penguwave.io | `SEED_ANALYST_PASSWORD` | own events |
| viewer@penguwave.io | `SEED_VIEWER_PASSWORD` | own events |

Stop with `docker compose down`. Add `-v` to also delete the database.

Keep your `.env` while you keep the database:
- A changed `POSTGRES_PASSWORD` is applied at the next start.
- `POSTGRES_USER` and `POSTGRES_DB` cannot change on an existing database; startup stops with a message.
- If `.env` is lost, the setup script refuses to create new values over an existing database.
- Seed passwords only apply to an empty database.

For frontend development with reload: `npm install && npm run dev` (http://localhost:5173), with the containers running.

## Authentication
- Login checks the Argon2id hash and returns a JWT (HS256), kept in `localStorage`.
- A session lasts 15 minutes from login. It is not extended by activity; after that you log in again.
- The user is reloaded on every request, so disabling, deleting or demoting an account applies at once.
- **Logout signs you out everywhere:** it ends your sessions on all browsers and devices, not only the current one.
- Logout, disabling and changing the password raise the user's token version, which rejects earlier tokens.
- Every failed login gets the same message, and is logged without the password.
- Failed logins are limited, see Rate limits.
- A user created by an admin gets a temporary password and must set their own strong one at first login. Until then the API answers 403 to everything except me, logout and the change itself.
- The API and the frontend send security headers, including a Content-Security-Policy.

## Authorization

Users can neither read other users' data nor perform actions their role does not allow. The API enforces this, so calling it directly does not get around it; hidden links and guarded routes in the frontend are only for usability.

### Which role can do what

| Capability | Admin | Analyst | Viewer |
|---|---|---|---|
| View events | All | Own only | Own only |
| Open details, search, filter | Yes | Yes | Yes |
| See IP addresses | Yes | Yes | **No** |
| See raw event data | Yes | Yes | **No** |
| Download events (JSON) | Yes | Yes | **No** |
| Manage users (list, add, role, enable/disable, delete) | Yes | **No** | **No** |
| Log in, log out, change own password | Yes | Yes | Yes |

### How the system prevents it

- **Identity comes only from the token**, which the server signs. Nothing in a request can change who the caller is or what role they have.
- **The account is reloaded on every request**, so disabling, deleting or demoting a user applies at once.
- **Every protected route declares its check** (`backend/app/auth.py`): signed in, password already changed, or admin. A test calls every route without a token and expects 401.
- **Other users' events:** queries filter by owner in the database. Asking for another user's event returns 404, the same as a missing one, so IDs cannot be probed.
- **User management:** every `/api/users` route requires the admin role (403 otherwise), so no one can promote themselves.
- **Admin accounts:** admins cannot delete, disable or change the role of their own account.
- **IP addresses:** a viewer's events have no `assetIp` or `sourceIp`, and addresses inside text read `[IP hidden]`.
- **Raw event data and download** are hidden from viewers by the frontend only. A viewer can still read their own events from the API, which contain no IP addresses.

## Rate limits

| Limit | Where | Value | Answer |
|---|---|---|---|
| Failed logins per address and email | API | 5 in 5 minutes; a success resets it | 429, `Retry-After` |
| Failed logins per address, any email | API | 30 in 5 minutes; successes do not count | 429, `Retry-After` |
| Wrong current password on change, per address and user | API | 5 in 5 minutes | 429, `Retry-After` |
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
- Stricter input: unknown fields, weak new passwords and changes to your own admin account return 400; too many requests return 429.

## Known gaps

**Sign-in and sessions**
- The token is in `localStorage`, so a script running on the page could read it. Session cookies are the next step (options and effort in `docs/DECISIONS.md`).
- No multi-factor authentication or account lockout, only the rate limits.
- The password rule checks length and character types, so common passwords such as `Password1!` pass.
- Admins cannot reset a user's password, and users can change theirs on screen only at first login.
- Seeded users are not asked to change their password.

**Rate limits**
- Held in memory by one API process; a restart clears them.
- With Docker Desktop, every browser on this machine appears as one address, so they share the limits.

**Data and infrastructure**
- No TLS, so no HSTS.
- Secrets reach the containers as environment variables, not as Docker secrets.
- The API connects to PostgreSQL as the database owner.
- No migration tool, backups or audit trail.
- Admins and analysts see IP addresses as stored. Replacing them with server names (see `THREATS.md`) is a planned improvement.
- Raw event data and download are hidden from viewers on screen only.
- `data/mock_events.json` contains IP addresses, so keep the repository private.

**Application and testing**
- Deleting a user has no confirmation step.
- No browser end-to-end tests or automated CI checks.

## Production deployment (not performed)

The Compose file is for local use. For production:

1. **One origin over HTTPS.** Terminate TLS in front of the app, redirect HTTP, add HSTS, and serve the API under `/api` on the same domain. Set `VITE_API_URL` and `CORS_ORIGINS` to that domain.
2. **Expose only the proxy.** Keep the API and database on a private network. The API trusts `X-Forwarded-For` from whatever reaches it, so it must never be reachable directly.
3. **Real client addresses.** Behind a load balancer, configure nginx's `real_ip` module to trust only that balancer, or all users share one rate limit.
4. **Secrets.** Use a secret manager or Docker secrets, generate new values for each environment, and rotate them.
5. **Database.** Give the API an account that cannot change the schema, run migrations separately, encrypt connections and storage, and test restoring backups.
6. **Accounts and data.** Replace the seeded users with named accounts, do not load the mock events, and keep `ENABLE_DOCS=false`.
7. **Several instances.** Move the rate limit counts to a shared store such as Redis.
8. **Monitoring and updates.** Collect the security logs and alert on repeated failures. Scan dependencies and images, and pin image versions by digest.
