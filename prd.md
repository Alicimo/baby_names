# Product Requirements Document: Baby Name Ranking App

## 1. Product overview

The Baby Name Ranking App is a small, self-hosted web application for collaboratively ranking baby names through repeated pairwise comparisons.

Alistair and Sophie each vote independently on the same shared pool of names. For every comparison, the active user selects their preferred name from two options. The application updates that user’s Elo scores and immediately presents another comparison.

A dashboard displays the current top ten names using:

* Alistair’s Elo score
* Sophie’s Elo score
* A combined score calculated as the arithmetic mean of both scores

The application will be hosted on a private home server and will not require authentication.

---

## 2. Goals

The application should:

* Make ranking a large set of names quick and low effort.
* Reduce each decision to a choice between exactly two names.
* Maintain separate preferences for Alistair and Sophie.
* Produce a shared combined ranking.
* Work well on a mobile browser.
* Require minimal administration after initial setup.
* Continue accepting comparisons indefinitely.

---

## 3. Non-goals

The initial version will not support:

* Authentication or user accounts
* More than two users
* Multiple ranking projects
* Editing names after database initialization
* Adding names through the web interface
* Comparison history or vote replay
* Recalculating Elo scores from historical votes
* Detailed statistics or analytics
* Draws, skips, or “no preference” votes
* A full ranking beyond the top ten

---

## 4. Technology stack

### Backend

* Python
* FastAPI
* SQLModel
* SQLite
* Jinja2

### Frontend

* Server-rendered Jinja templates
* Lightweight vanilla JavaScript where required
* Mobile-first CSS
* Optional HTMX for partial page updates

A separate frontend framework such as React or Vue is not required.

### Deployment

* Docker
* Docker Compose
* Persistent SQLite database mounted as a Docker volume

---

## 5. Users

The application has two fixed users:

* Alistair
* Sophie

There are no accounts or login process.

The comparison page contains a visible toggle that determines which person is currently voting. The selected user controls which Elo scores are updated.

---

## 6. Name import and initialization

### Input files

The application receives two plain-text files:

```text
data/alistair.txt
data/sophie.txt
```

Each file contains one name per line.

Example:

```text
Oliver
Henry
Anna Maria
```

### First-start behavior

When the application starts, it checks whether any names exist in the database.

When the database is empty, the application must:

1. Read both text files.
2. Combine them into one shared pool.
3. Remove leading and trailing whitespace.
4. Ignore empty lines.
5. convert each name to title case.
6. Deduplicate names after title-case normalization.
7. Persist only the normalized, deduplicated names.
8. Create an Elo record for both users for every name.

For example:

```text
oliver
OLIVER
 Oliver
```

becomes one persisted name:

```text
Oliver
```

Names with different spellings remain separate.

For example:

```text
Sara
Sarah
```

are two different names.

### Subsequent starts

Once names exist in the database:

* The application must not reread or reimport the text files.
* The persisted database becomes the sole source of truth.
* Changes to the text files must have no effect.

The name pool is static after initialization.

### Initialization failures

Startup must fail with a clear error when:

* Either input file is missing.
* A file cannot be read.
* Fewer than two unique normalized names remain.
* The database cannot be initialized.

---

## 7. Data model

The schema should use SQLModel.

### Name

Represents one normalized name in the shared pool.

Fields:

```text
id: integer, primary key
display_name: string, unique, indexed
```

### NameRating

Represents one user’s current rating and lightweight comparison metadata for one name.

Fields:

```text
id: integer, primary key
name_id: integer, foreign key to Name
person: enum or constrained string
rating: float
comparison_count: integer
win_count: integer
last_compared_at: nullable datetime
```

Valid values for `person`:

```text
alistair
sophie
```

A unique constraint must exist on:

```text
(name_id, person)
```

Each name therefore has exactly two rating records.

### Comparison history

Individual votes will not be persisted.

After a vote, only the current rating and aggregate metadata are stored.

This means Elo ratings cannot be reconstructed or replayed from earlier comparisons.

---

## 8. Elo system

### Initial rating

Every name starts at:

```text
1500
```

for both Alistair and Sophie.

### K-factor

The Elo K-factor is:

```text
32
```

### Independent ratings

A comparison updates only the active user’s ratings.

For example, when Sophie selects Oliver over Henry:

* Sophie’s Oliver rating increases.
* Sophie’s Henry rating decreases.
* Alistair’s ratings remain unchanged.

### Expected score

For name A against name B:

```text
expected_a = 1 / (1 + 10 ** ((rating_b - rating_a) / 400))
```

### Rating update

For the winning name:

```text
new_rating = old_rating + 32 × (1 - expected_score)
```

For the losing name:

```text
new_rating = old_rating + 32 × (0 - expected_score)
```

### Combined score

The combined score is calculated dynamically:

```text
combined_score =
    (alistair_rating + sophie_rating) / 2
```

The combined score is not persisted.

---

## 9. Pair-selection algorithm

The application should use an Elo-aware pairing strategy.

The goal is to show informative comparisons while keeping the interaction fast and preventing the same small group of names from dominating.

### Selection process

For the active user:

1. Prefer names with fewer comparisons so under-sampled names continue to appear.
2. Select a first eligible name.
3. Prefer a second name with a similar Elo score.
4. Randomly choose from the eligible nearby names.
5. Occasionally allow a broader random pairing.
6. Never compare a name against itself.
7. Allow previously seen pairs to appear again.
8. Temporarily avoid names shown in the most recent comparisons.

### Suggested defaults

```text
ELO_SIMILARITY_WINDOW = 150
RANDOM_PAIR_PROBABILITY = 0.15
RECENT_NAME_COOLDOWN = 2
```

These values should be configurable.

The algorithm does not need to guarantee that every pair is shown.

Comparisons continue indefinitely.

---

## 10. Dashboard

The dashboard is the application’s landing page.

Route:

```text
GET /
```

### Content

The dashboard displays the top ten names ordered by combined Elo score.

Columns:

| Rank | Name | Combined | Alistair | Sophie |
| ---: | ---- | -------: | -------: | -----: |

Ratings may be rounded to the nearest whole number for display.

### Primary action

The dashboard contains a prominent button:

```text
Start Comparing
```

Selecting it opens the comparison page.

### Scope

The dashboard shows only:

* Current rank
* Name
* Combined Elo score
* Alistair’s Elo score
* Sophie’s Elo score

It does not show:

* Wins
* Losses
* Comparison counts
* Rating history
* Charts
* Names ranked below the top ten

---

## 11. Comparison page

Route:

```text
GET /compare
```

The comparison page is optimized for rapid use on a mobile phone.

### Active-user selector

A clearly visible toggle appears at the top of the page:

```text
Alistair | Sophie
```

The active selection determines whose Elo scores are displayed internally and updated by the next vote.

The active user should remain selected across successive comparisons during the browser session.

### Dashboard exit

The page must provide a clear way to stop comparing and return to the dashboard.

A persistent control should appear in the page header, such as:

```text
← Rankings
```

or:

```text
Exit
```

Selecting it must:

* Return immediately to the dashboard.
* Not record a comparison.
* Not alter either name’s rating.
* Remain accessible without scrolling.

The browser’s standard Back action should also work normally.

### Comparison layout

The page displays exactly two names.

On a portrait mobile screen:

* One name occupies a large upper block.
* The other name occupies a large lower block.
* Each entire block is a button.
* The controls should fit on one screen without normal page scrolling.

Example:

```text
┌─────────────────────────┐
│ Alistair | Sophie       │
│              Rankings → │
├─────────────────────────┤
│                         │
│         Oliver          │
│                         │
├─────────────────────────┤
│                         │
│          Henry          │
│                         │
└─────────────────────────┘
```

### Voting behavior

When either name is selected:

1. The selected name is treated as the winner.
2. The other name is treated as the loser.
3. The active user’s two Elo ratings are updated.
4. Comparison and win counters are updated.
5. `last_compared_at` is updated for both names.
6. The next pair is selected.
7. The page immediately displays the next comparison.

There is:

* No confirmation dialog.
* No undo action.
* No draw.
* No skip option.
* No requirement to return to the dashboard between comparisons.

---

## 12. Application routes

Suggested routes:

```text
GET  /
GET  /compare
POST /compare
```

### `GET /`

Returns the dashboard with the top ten combined rankings.

### `GET /compare`

Returns a newly selected pair for the requested or currently active user.

### `POST /compare`

Accepts:

```text
person
winner_name_id
loser_name_id
```

The endpoint must:

* Validate the person.
* Confirm both names exist.
* Confirm the names are different.
* Update the correct user’s Elo scores in one database transaction.
* Update aggregate metadata.
* Select and return the next comparison.

A server-side transaction should prevent a partially applied rating update.

---

## 13. User interface requirements

### Mobile-first behavior

The comparison interface should:

* Use large touch targets.
* Avoid small links near the voting areas.
* Avoid accidental double submissions.
* Require no horizontal scrolling.
* Avoid ordinary vertical scrolling during comparison.
* Make the active voter unmistakable.
* Keep the dashboard exit visible.
* Load the next comparison quickly.

### Desktop behavior

On wider displays, the two comparison options may appear:

* Vertically, matching the mobile interface; or
* Side by side

The mobile experience takes priority.

### Accessibility

The application should:

* Use semantic HTML buttons.
* Support keyboard focus.
* Provide visible focus styles.
* Maintain adequate text contrast.
* Avoid relying only on color to identify the active user.
* Allow each name to be selected using the keyboard.

---

## 14. Configuration

Configuration may be provided through environment variables or a settings class.

Suggested settings:

```text
DATABASE_URL
ALISTAIR_NAMES_FILE
SOPHIE_NAMES_FILE
INITIAL_ELO = 1500
K_FACTOR = 32
ELO_SIMILARITY_WINDOW = 150
RANDOM_PAIR_PROBABILITY = 0.15
RECENT_NAME_COOLDOWN = 2
```

A lightweight settings library such as `pydantic-settings` may be used.

---

## 15. Suggested project structure

```text
baby-name-ranker/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── elo.py
│   ├── pairing.py
│   ├── initialization.py
│   ├── routes/
│   │   ├── dashboard.py
│   │   └── comparison.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   └── compare.html
│   └── static/
│       ├── app.css
│       └── app.js
├── data/
│   ├── alistair.txt
│   └── sophie.txt
├── tests/
│   ├── test_initialization.py
│   ├── test_elo.py
│   ├── test_pairing.py
│   └── test_routes.py
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

---

## 16. Error handling

### Invalid vote submission

The application must reject votes when:

* The user is invalid.
* Either name does not exist.
* The winner and loser are the same.
* The submitted pair does not match a valid comparison.

The application should not partially update ratings.

### Database errors

Database failures should:

* Roll back the transaction.
* Preserve the previous ratings.
* Display a simple error page or retry option.
* Log enough information for local debugging.

### Pair-selection failure

When fewer than two names are available, the comparison page must not load and should show a clear configuration error.

---

## 17. Testing requirements

### Name initialization tests

Verify that the application:

* Imports both files.
* Removes blank lines.
* Trims whitespace.
* Applies title case.
* Deduplicates normalized names.
* Imports only on an empty database.
* Does not reimport after initialization.
* Rejects fewer than two unique names.

### Elo tests

Verify that:

* The winner gains rating.
* The loser loses rating.
* Only the active user’s ratings change.
* Rating updates match the expected Elo formula.
* Combined ratings are calculated correctly.

### Pair-selection tests

Verify that:

* Two different names are always returned.
* Pair selection uses the active user’s ratings.
* Similar ratings are preferred.
* Under-sampled names receive selection priority.
* Random broader pairings remain possible.
* Recently displayed names are temporarily deprioritized.
* Previously seen pairs remain eligible.

### Route tests

Verify that:

* The dashboard is the landing page.
* The dashboard contains no more than ten names.
* Rankings are ordered by combined score.
* A comparison vote updates the database.
* A successful vote returns another pair.
* The dashboard exit records no vote.
* Invalid vote submissions do not change ratings.

---

## 18. Acceptance criteria

The MVP is complete when:

1. The application starts using FastAPI, SQLModel, SQLite, and Jinja templates.
2. Two plain-text files are imported automatically when the database is empty.
3. Names are trimmed, converted to title case, combined, and deduplicated.
4. The normalized name pool is persisted and remains static.
5. Each name has independent Elo ratings for Alistair and Sophie.
6. All ratings start at 1500.
7. Votes use a K-factor of 32.
8. The dashboard is the landing page.
9. The dashboard displays the top ten names by combined score.
10. The dashboard displays combined, Alistair, and Sophie ratings.
11. The dashboard provides a prominent Start Comparing button.
12. The comparison page provides an Alistair/Sophie toggle.
13. The comparison page presents exactly two names.
14. Every submitted comparison has one winner and one loser.
15. The active user’s Elo ratings update immediately.
16. A new comparison appears immediately after each vote.
17. Comparisons may continue indefinitely.
18. Pair selection is Elo-aware and includes occasional broader pairings.
19. Previously compared pairs may appear again.
20. Recently displayed names are temporarily deprioritized.
21. A persistent exit control returns from comparison mode to the dashboard.
22. Exiting comparison mode does not record or modify a vote.
23. No authentication is required.
24. The application operates entirely within the private home network.

---

## 19. Future enhancements

Potential later additions include:

* Full rankings page
* Undoing the most recent vote
* Name removal or disqualification
* Export to CSV
* Ranking-change charts
* Comparison history
* Head-to-head records
* Confidence or uncertainty estimates
* Additional users
* Multiple projects
* Configurable ranking algorithms

These are outside the MVP and should not complicate its initial implementation.
