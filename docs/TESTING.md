# Testing

| Suite | What it covers | Command |
|---|---|---|
| Backend unit | Password rule, hashing, and every contract endpoint with a fake database | `docker compose run --rm --build backend-tests pytest tests/unit -v -p no:cacheprovider` |
| Backend unit + integration | The above plus the API against PostgreSQL | `docker compose run --rm --build backend-tests` |
| Live API calls | Real HTTP requests to the running backend, one test per contract endpoint | `docker compose run --rm --build live-tests` |
| Frontend (npm) | API wrapper, route guards, role and status changes, markup shown as text | `npm test` |

Run `./scripts/setup-env.sh` once first. Integration tests use their own database, `penguwave_test`, and refuse to drop tables anywhere else.
Live tests use the real database and delete the temporary user they create. They need the seeded admin password to be unchanged.
There are no browser end-to-end tests yet.

## Edge cases

| Area | Cases |
|---|---|
| Password rule | Exactly 8 and 128 characters; 7 and 129; each missing character type; space and non-ASCII characters |
| Hashing | Salted Argon2id; empty, missing or corrupt stored hash never verifies |
| Login | Wrong password, unknown email, disabled account and injection string give the same answer; email case; empty, oversized, extra or invalid JSON input; password not echoed in errors |
| Tokens | Missing, garbage, expired, forged and unsigned tokens; logout ends all of that user's tokens and nobody else's |
| Admin only | Every user route without a token (401) and as analyst or viewer (403); self-promotion |
| Users | Duplicate email in another case; weak password; client-chosen id; empty update; unknown id; admin locking themselves out |
| Account changes | Disable then re-enable does not revive old tokens; role change applies to a live token; deleted user stays deleted after reseeding and their events remain for admins |
| Events | Own events only; another user's event is indistinguishable from a missing one; query parameters cannot widen access; seeding twice adds nothing |
| Contract shape | List and single event equal the source data field for field; login returns only id, email and role |
| Frontend | Signed out on every route; rejected stored token; non-admin on `/users`; missing `VITE_API_URL`; timeout; offline logout; non-JSON error; markup in description and search |

## Found by these tests
An empty stored password hash could be verified with the internal dummy password. Fixed in `backend/app/passwords.py`, covered by `test_missing_or_corrupt_hash_never_verifies`.
