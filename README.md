# BMS Ticket Notifier

Automatically monitors [BookMyShow](https://in.bookmyshow.com) for ticket availability and sends you an email alert when something changes.

Runs on GitHub Actions every 5 minutes. GitHub-hosted scheduled workflows cannot run every minute, and scheduled runs may be delayed during periods of high load.

## How It Works

1. Fetches showtimes from the BookMyShow API for a given movie URL
2. Compares results with the previous check (stored in `bms_state.json`)
3. Sends an HTML email through Gmail if anything changed (new shows, dates opening, availability updates)

## Setup

### 1. Fork this repository

### 2. Set GitHub Secrets

Go to **Settings → Secrets and variables → Actions** and add:

| Secret | Description |
|--------|-------------|
| `GMAIL_ADDRESS` | Gmail address used to send and receive alerts |
| `GMAIL_APP_PASSWORD` | Gmail app password (requires 2-Step Verification) |
| `GMAIL_CC` | Optional comma-separated CC addresses |

### 3. Monitoring configuration

Set the repository Actions variable `BMS_URL` to the BookMyShow URL for the movie to monitor. The workflow filters to `Rakki Cinemas: OMR, Kelambakkam` only. Every run checks today's date in Chennai and all dates currently listed by BookMyShow. The movie can be changed by updating `BMS_URL`, without editing the workflow.

**Time periods:** `morning` (6–12), `afternoon` (12–16), `evening` (16–19), `night` (19–24)

### 4. Trigger the workflow

Go to **Actions → BMS Ticket Checker** and click **Run workflow**, or wait for it to run automatically every 5 minutes.

## Local Usage

Requires Python 3.14+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --frozen
uv run --env-file .env main.py
```

Keep `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD`, and optionally `GMAIL_CC` in the local `.env` file; do not commit it. For GitHub Actions, configure them as repository Actions secrets instead.

## Notifications

You'll receive an email when:
- A new showtime is added
- A date opens for booking
- Seat availability changes (e.g. sold out → available)

Emails show a summary of what changed and the current status of all monitored shows, grouped by theatre.
