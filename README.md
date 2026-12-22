# Baby Name Ranker

A small, self-hosted web application for two people to rank baby names
through simple pairwise comparisons.

<p align="center">
  <img src="docs/voting-desktop.png" alt="Desktop voting screen with Jane and Emma side by side" width="640">
</p>

## Features

- Independent Elo ratings for each person
- Shared top ten ranked by average Elo
- Smart pairing that prioritizes less frequently compared names
- Mobile-friendly interface
- Persistent SQLite storage

## Getting Started

Requires Python 3.13 and [uv](https://docs.astral.sh/uv/).

1. Replace the example names in `data/person_a.txt` and `data/person_b.txt`, one name per line.
2. Start the application with `uv run uvicorn app.main:app`.
3. Open http://localhost:8000.

The application has no authentication and is intended for trusted networks.

## Configuration

Optional settings are documented in `.env.example`. Copy it to `.env` to customize.
Set a private, random `SECRET_KEY` for shared deployments.

Names are imported and deduplicated on first startup only.
To start over, stop the application and delete `data/baby_names.db`.
This permanently removes all ratings.
