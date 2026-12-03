"""Call the scoped maintenance endpoints. A scheduled run is always bounded."""
import json
import os
import sys
import urllib.error
import urllib.request
from urllib.parse import urlsplit

base = os.environ["API_ORIGIN"].rstrip("/")
if urlsplit(base).scheme != "https":
    sys.exit("Configure an HTTPS API_ORIGIN")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def call(path):
    req = urllib.request.Request(base + path, method="POST", headers={
        "Authorization": "Bearer " + os.environ["MAINTENANCE_TOKEN"]})
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=240) as res:
            return json.load(res)
    except urllib.error.HTTPError as exc:
        sys.exit(f"Maintenance returned HTTP {exc.code}. Inspect backend logs and quota.")


partial = False
for row in call("/ops/maintenance/sync")["results"]:
    print(row)
    partial |= "error" in row
if os.getenv("INDEX_ENABLED", "true").lower() == "true":
    for _ in range(3):
        result = call("/ops/maintenance/index?limit=24")
        print(result)
        if not result["remaining"]:
            break
if partial:
    sys.exit("One or more employer boards failed to refresh")
