# MVP Summit Feedback

A FastAPI web app for collecting real-time session feedback at the MVP Summit. Supports in-person kiosks with QR codes, online submission, voice capture, and an admin dashboard for reviewing and exporting responses.

## Features

- **QR Code Check-in** — Generate per-topic QR codes that link attendees directly to the feedback form
- **Kiosk Mode** — Simplified tablet interface for in-person feedback stations (`/kiosk/{topic}`)
- **Voice Capture** — Browser-based speech-to-text feedback submission
- **Online Form** — Topic picker landing page for remote attendees
- **Admin Dashboard** — Filter, review, and export feedback with login protection

## Quick Start

```bash
# 1. Navigate to the project
cd mvp-summit-feedback

# 2. Create a virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env
# Edit .env — set SECRET_KEY, ADMIN_PASSWORD, etc.

# 5. Run the app
uvicorn app.main:app --reload

# 6. Open http://localhost:8000
```

The SQLite database (`db/feedback.db`) is created automatically on first run.

## Docker

```bash
# Build
docker build -t mvp-summit-feedback .

# Run
docker run -p 8000:8000 \
  -e SECRET_KEY=your-secret-key \
  -e ADMIN_PASSWORD=your-admin-password \
  -v feedback-data:/app/db \
  mvp-summit-feedback
```

Mount `/app/db` as a volume to persist the database across container restarts.

## Generating QR Codes

Generate QR codes that link to the feedback form for each topic:

```bash
python -m app.qr_generator
```

Output is saved to the `qr_output/` directory.

## URL Reference

| URL | Purpose |
|-----|---------|
| `/` | Landing page — topic picker for online attendees |
| `/submit?topic=X&source=Y` | Feedback form with optional topic/source params |
| `/kiosk/{topic}` | Kiosk mode — simplified tablet interface |
| `/voice` | Voice capture — browser speech-to-text |
| `/admin` | Admin dashboard — login, filter, export |

## Configuration

Environment variables (see `.env.example`):

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_NAME` | Application display name | `MVP Summit Feedback` |
| `SECRET_KEY` | Secret key for session signing | *(required)* |
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./db/feedback.db` |
| `ADMIN_USERNAME` | Admin login username | `admin` |
| `ADMIN_PASSWORD` | Admin login password | *(required)* |
| `BASE_URL` | Base URL for QR code links | `http://localhost:8000` |

## Architecture

```
app/
├── main.py          # FastAPI app entry point
├── models.py        # SQLAlchemy models
├── database.py      # DB engine and session setup
├── schemas.py       # Pydantic schemas
├── auth.py          # Authentication logic
├── seed.py          # Database seeding
└── routers/         # Route handlers
static/              # CSS, JS, images
templates/           # Jinja2 HTML templates
db/                  # SQLite database (auto-created)
qr_output/           # Generated QR code images
```

Built with **FastAPI**, **SQLAlchemy**, **Jinja2**, and **SQLite**.
