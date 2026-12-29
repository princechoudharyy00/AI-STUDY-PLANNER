# PlanX — AI Study Planner

A responsive study planning dashboard built with Flask, SQLAlchemy and SQLite. Students can manage subjects and tasks, generate a timetable, track completion, keep reminders, and use an optional AI tutor.

## Requirements

- Python 3.10 or newer
- pip
- Optional: an OpenAI API key for AI generated tutor answers

## Run locally

1. Open a terminal in this project directory.
2. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env`. Set `SECRET_KEY` to a long random value. Add `OPENAI_API_KEY` to enable the live tutor; with no key, the clearly labelled demo tutor explains how to configure it.
5. Start the server:

   ```powershell
   python -m flask --app app run --debug
   ```

6. Visit <http://127.0.0.1:5000> and create an account. The SQLite database is created in `database/study_planner.db` on first launch.

The app uses SQLite by default and accepts an optional SQLAlchemy `DATABASE_URL`. Keep `.env` private. For deployment, set a strong `SECRET_KEY`, enable HTTPS, and set `COOKIE_SECURE=true`.

## Features

- Signup and login with Werkzeug password hashing and server-side session cookies
- Per-user subjects, exam dates, strength levels, task schedules and completion tracking
- Study plan generator that prioritizes weak subjects and subjects with approaching exams
- Reminder creation, completion and deletion
- Weekly study analytics and subject progress charts using Chart.js
- Persistent tutor chat history, with OpenAI called only from the Python backend
- Responsive desktop, tablet and mobile layouts

## API overview

Authenticated JSON APIs use the session cookie and the `X-CSRF-Token` returned from `GET /api/session`.

| Path | Methods | Purpose |
|---|---|---|
| `/api/register`, `/api/login`, `/api/logout` | POST | Authentication |
| `/api/profile` | GET, PUT | Profile and preferences |
| `/api/dashboard` | GET | Overview and weekly analytics data |
| `/api/subjects` | GET, POST | List and add subjects |
| `/api/subjects/<id>` | DELETE | Remove subject and its tasks |
| `/api/plan/generate` | POST | Generate scheduled study sessions |
| `/api/tasks` | GET, POST | List and add tasks |
| `/api/tasks/<id>` | PATCH, DELETE | Edit, complete or delete tasks |
| `/api/reminders` | GET, POST | List and add reminders |
| `/api/reminders/<id>` | PATCH, DELETE | Complete or delete reminders |
| `/api/chat` | GET, POST, DELETE | Read history, ask tutor, clear history |

## Notes

The planner creates a repeatable study schedule from the user’s available hours and subjects; it does not claim to use an AI model. The AI tutor switches to OpenAI only when the server has an API key. CDN hosted fonts, icons and Chart.js require an internet connection in the browser.
