# Decisions

| Decision | Reason |
|---|---|
| FastAPI + PostgreSQL, existing React + Vite frontend | Chosen stack; request validation built in |
| Proof of concept follows `docs/api_contract.md` first | Working app early, hardening after |
| Bearer JWT for the proof of concept, session cookies later | Quick start; cookies allow revocation and hide the token from scripts |
| Users see their own events, admins see all | Assignment: no access to other users' data |
| Analyst and viewer have the same permissions | No difference required |
| Email is the login name | Matches the existing form and contract |
| Argon2id password hashes; 8+ characters with lower, upper, number, special | Resists guessing and database theft |
| IP addresses are replaced by server names for every role | Threat description: addresses are not shown directly |
| Docker Compose from the proof of concept on | One command runs database, API and frontend |
