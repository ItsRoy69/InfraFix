#!/bin/bash
set -e
cat > /app/client.py <<'EOF'
import time
import urllib.request
import urllib.error

def fetch_items(base_url):
    items = []
    cursor = None
    while True:
        url = base_url + "/items" + (("?cursor=" + cursor) if cursor else "")
        request = urllib.request.Request(url, headers={"Authorization": "Bearer demo"})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=2) as response:
                    import json
                    payload = json.loads(response.read())
                    items.extend(payload["items"])
                    cursor = payload.get("next")
                    break
            except urllib.error.HTTPError as exc:
                if exc.code != 429:
                    raise
                time.sleep(0.05 * (attempt + 1))
        if not cursor:
            return items
EOF
