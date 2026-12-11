#!/usr/bin/env bash
# Checks both rate limits on the running stack without blocking your browser:
# requests are sent from inside the backend container, which has its own address.
set -euo pipefail
cd "$(dirname "$0")/.."

docker compose exec -T backend python - <<'PY'
import json, time, uuid, urllib.request, urllib.error

def status(url, body=None, method=None):
    request = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                     {"Content-Type": "application/json", "Origin": "http://localhost:8088",
                                      "Access-Control-Request-Method": "GET"}, method=method)
    try:
        return urllib.request.urlopen(request).status
    except urllib.error.HTTPError as error:
        return error.code

def until_blocked(url, bodies, method=None):
    for count, body in enumerate(bodies):
        if status(url, body, method) == 429:
            return count
    return None

# 1. Login, per address (random emails, no real account is touched)
bodies = [{"email": f"{uuid.uuid4().hex}@example.com", "password": "wrong"} for _ in range(40)]
count = until_blocked("http://127.0.0.1:3001/api/auth/login", bodies)
print(f"login limit: blocked after {count} failures" if count is not None else "login limit: NOT blocked")
print("  (0 means it is still blocked from an earlier run)" if count == 0 else "", end="")

# 2. nginx request limit (health requests, no login needed)
start = time.time()
count = until_blocked("http://frontend:3001/api/health", [None] * 200)
print(f"\nnginx limit: blocked after {count} requests in {time.time() - start:.1f}s" if count is not None
      else "\nnginx limit: NOT blocked")

# 3. nginx limit on CORS preflights (OPTIONS), which has its own, smaller allowance
count = until_blocked("http://frontend:3001/api/events", [None] * 200, "OPTIONS")
print(f"nginx preflight limit: blocked after {count} requests" if count is not None
      else "nginx preflight limit: NOT blocked")
PY

set -a; . ./.env; set +a
code=$(curl -s -o /dev/null -w '%{http_code}' "http://localhost:${BACKEND_PORT:-3001}/api/auth/login" \
  -H 'Content-Type: application/json' \
  -d "{\"email\":\"admin@penguwave.io\",\"password\":\"$SEED_ADMIN_PASSWORD\"}")
echo "your address, admin login: $code (200 means you are not blocked)"
