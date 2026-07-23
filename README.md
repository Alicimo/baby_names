# Baby Name Ranker

A small, self-hosted FastAPI application for Alistair and Sophie to rank a shared pool of baby names through pairwise choices. Each voter has independent Elo ratings, while the dashboard shows a combined top ten.

## Features

- Automatic one-time import from two text files
- Independent Elo ratings with a K-factor of 32
- Elo-aware pairing with under-sampled-name priority and recent-name cooldowns
- Mobile-first, no-scroll comparison screen
- Signed browser-session persistence for the active voter and current pair
- Transactional vote updates with invalid and replayed pair rejection
- Simple local deployment through `uv` with persistent SQLite storage

## Local Setup

Requirements: Python 3.13 and [uv](https://docs.astral.sh/uv/).

1. Replace the starter names in `data/alistair.txt` and `data/sophie.txt`. Use one name per line.
2. Install dependencies with `uv sync`.
3. Optionally copy `.env.example` to `.env` and change the settings.
4. Start the server with `uv run uvicorn app.main:app --reload`.
5. Open `http://localhost:8000`.

The first start normalizes, deduplicates, and imports both files. Once `data/baby_names.db` contains names, text-file changes are intentionally ignored. To restart with a different pool during development, stop the app and delete `data/baby_names.db` before starting it again. This erases all ratings.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///data/baby_names.db` | SQLAlchemy database URL |
| `ALISTAIR_NAMES_FILE` | `data/alistair.txt` | First import file |
| `SOPHIE_NAMES_FILE` | `data/sophie.txt` | Second import file |
| `INITIAL_ELO` | `1500` | Rating assigned during import |
| `K_FACTOR` | `32` | Elo update sensitivity |
| `ELO_SIMILARITY_WINDOW` | `150` | Nearby-rating pairing window |
| `RANDOM_PAIR_PROBABILITY` | `0.15` | Chance of a broad random pairing |
| `RECENT_NAME_COOLDOWN` | `2` | Recent comparisons to deprioritize |
| `SECRET_KEY` | random per process | Signs browser session cookies |

Set a private, random `SECRET_KEY` on any shared deployment. Configuration changes to Elo behavior apply on restart; `INITIAL_ELO` only affects a new, empty database.

## Development

Run the automated checks:

```sh
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

The application intentionally stores no comparison history. A vote updates only each name's current rating and aggregate counters, so previous ratings cannot be replayed or reconstructed.
