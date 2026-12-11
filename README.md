# PenguWave: Security Operations Portal

Portal for viewing security events and managing users. React + Vite frontend, FastAPI backend, PostgreSQL.
This is the proof of concept: see **Known gaps** before using it for anything real.

Related documents: [threats](THREATS.md), [decisions](DECISIONS.md), [testing](TESTING.md), [API contract](docs/api_contract.md).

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

## Authorization
Enforced by the API. Hidden links and guarded routes in the frontend are only for usability.
- `/api/users` requires the admin role.
- Event queries filter by owner in the database. Another user's event returns 404.
- Admins cannot delete, disable or demote themselves.
- IP addresses are replaced by server names before a response is sent.

## Differences from the API contract
- Events return `sourceName` instead of `sourceIp`, and no `assetIp`.
- Events include `userId`.
- Added `GET /api/health`.

## Known gaps
- No login rate limit yet.
- The token is readable by scripts (`localStorage`); session cookies are the next step.
- No TLS, security headers or Content-Security-Policy.
- Admins cannot disable users or change roles from the UI; the API supports it.
- `data/mock_events.json` contains the real IPs, so keep the repository private.
## Production deployment (not performed)
Serve frontend and API from one origin behind TLS with HSTS and security headers, do not publish the API port, keep secrets in a secret manager or Docker secrets, give the API a database account with only the rights it needs, back up the database, share the rate limit between instances, and send security logs somewhere that can alert.
