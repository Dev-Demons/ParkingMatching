# Parking Quote Aggregation

Fetches airport parking quotes from 4 providers, normalizes them, and finds the same garage listed across different sites — showing the cheapest option side-by-side.

---

## Install

Requires **Python 3.11+**

```bat
install.bat
```

This will create a `.venv` virtual environment and install all dependencies.

---

## Run

> **Note:** Run all commands from the folder that **contains** `parking_matching/` (one level above this folder).

```bash
python -m main --airports JFK LGA --start 2026-02-26 --end 2026-02-27 --clear
```

### Options

| Flag | Description | Default |
|------|-------------|---------|
| `--airports` | One or more IATA codes | `JFK LGA` |
| `--start` | Check-in date `YYYY-MM-DD` | tomorrow |
| `--end` | Check-out date `YYYY-MM-DD` | day after |
| `--clear` | Wipe database before fetching | off |

---

## Expected Output

```
[airportparking]       JFK ->  7 lots
[spothero]             JFK -> 12 lots
[parkwhiz]             JFK ->  6 lots
[cheapairportparking]  JFK ->  3 lots

[airportparking]       LGA ->  7 lots
[spothero]             LGA -> 17 lots
[parkwhiz]             LGA -> 43 lots
[cheapairportparking]  LGA ->  5 lots

Normalized:  100 lots
Matched:      21 cross-provider pairs
Aggregated:   14 canonical facilities
```

Three files are written to `output/`:

| File | Description |
|------|-------------|
| `normalized_data.json` | Every lot from every provider in a common format |
| `matches.json` | Cross-provider pairs with confidence score |
| `aggregated.json` | One record per garage, all provider prices side-by-side |

### Example `aggregated.json` entry

```json
{
  "canonical_name": "Purchase Park 2 Fly (JFK)",
  "airport_code": "JFK",
  "providers": {
    "airportparking": 23.99,
    "spothero": 44.94
  },
  "cheapest_provider": "airportparking",
  "confidence_score": 0.8441
}
```

---

## Test

```bash
python -m pytest tests/ -v
```

---

## Dashboard

```bash
python -m dashboard
```

Displays a summary table of matched facilities and prices in the terminal.
