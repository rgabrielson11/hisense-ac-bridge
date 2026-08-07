# hisense-ac-patched

Patched build of `deiger/aircon` for hismart-us (AI-Home) US Fahrenheit units.

## What's fixed

1. **`app_mappings.py`** — `hismart-us` removed from `CELSIUS_BASED_APPS`
   (upstream v0.3.17 bug causing double F→C→F conversion).
2. **`config_airconditionergarage.json`** — baked into image with `temp_type: F`
   so the LAN key is available immediately on startup.
3. **`options.json`** — no `app` block, so cloud discovery is never attempted
   (avoids the 401 Unauthorized loop).

## Deploy

```bash
# 1. Build and start (from the directory containing this zip's contents)
docker compose up -d --build

# 2. Check logs - should connect directly to AC with no 401 errors
docker logs -f hisense-ac
```

## Local setup files (not in git)

Copy the example files below and fill in your own values before building - both contain device/network-specific data and are gitignored:

- `options.json.example` -> `options.json` (MQTT broker connection)
- `config_airconditionergarage.json.example` -> `config_airconditionergarage.json` (AC unit LAN key, obtained via the aircon package's discovery step - see upstream deiger/aircon docs)
