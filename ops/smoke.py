"""Read-only post-release checks. Never send production credentials."""
import json
import os
import urllib.request
from urllib.parse import urlsplit

api = os.environ["API_ORIGIN"].rstrip("/")
site = os.environ["FRONTEND_ORIGIN"].rstrip("/")
for url in (api, site):
    if urlsplit(url).scheme != "https":
        raise SystemExit("Set exact HTTPS origins")
for path, field, value in (("/health", "status", "healthy"), ("/ready", "status", "ready"),
                           ("/version", "commit", os.getenv("EXPECTED_COMMIT"))):
    with urllib.request.urlopen(api + path, timeout=90) as r:
        data = json.load(r)
        if not data.get(field) or (value and data[field] != value):
            raise SystemExit("Unexpected API response " + path)
        if r.headers.get("Cache-Control") != "no-store":
            raise SystemExit("API cache control missing")
req = urllib.request.Request(api + "/auth/me", method="OPTIONS", headers={
    "Origin": site, "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "authorization"})
with urllib.request.urlopen(req, timeout=15) as r:
    if r.headers.get("Access-Control-Allow-Origin") != site:
        raise SystemExit("CORS preflight failed")
with urllib.request.urlopen(site, timeout=30) as r:
    if b'id="root"' not in r.read(200000) or not r.headers.get("Content-Security-Policy"):
        raise SystemExit("Frontend build or security headers missing")
print("Frontend, liveness, schema readiness, version and browser preflight passed")
