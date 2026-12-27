# Tomato — Food Delivery & Live Tracking App

Tomato is a simple food-delivery system where customers order food, restaurants prepare it, delivery riders pick it up, and everyone can see live updates in real time.

---

## How It Works (in Plain English)

1. **Customer places an order** and pays for it.
2. **Restaurant accepts** the order and marks it **Ready** when the food is packed.
3. **Nearby Rider gets the job** automatically (the app finds the closest available rider within 5 km).
4. **Live Tracking:** The customer watches the order move step-by-step with a live arrival time (ETA):
   `PLACED` → `ACCEPTED` → `READY` → `PICKED_UP` → `DELIVERED`
5. **Support Chat:** If a customer asks *"Where is my order?"*, a built-in helper checks the real order status and replies clearly.

---

## What You Need Before Starting

- **Python** installed on your computer
- **Redis** running (a small helper service that keeps track of where riders are right now)
  - *Windows tip:* Use Docker (`redis:7`) or WSL, because older Windows Redis versions don't support location search.

---

## Easy Setup (3 Steps)

### Step 1: Install the required packages
Open your terminal in this folder and run:
```bash
pip install -r requirements.txt
```

### Step 2: Create your settings file
Copy the example settings file to `.env`:
```powershell
# Windows
Copy-Item .env.example .env
```
```bash
# Mac / Linux
cp .env.example .env
```

### Step 3: Add sample test users
Run this once to create demo accounts for a customer, restaurant, rider, and admin:
```bash
python -m scripts.seed
```

---

## How to Start the App

You need **two terminal windows** open at the same time:
- **Window 1** runs the website and API.
- **Window 2** runs the background worker that assigns orders to riders.

### On Windows (PowerShell)

**Window 1 (Website & API):**
```powershell
python -m flask --app run:app run --debug --host 0.0.0.0 --port 8000
```

**Window 2 (Rider Dispatch Worker):**
```powershell
Get-Content .env | ForEach-Object { if ($_ -match '^\s*([^#][^=]*)=(.*)$') { [Environment]::SetEnvironmentVariable($matches[1].Trim(), $matches[2].Trim(), 'Process') } }
python -m celery -A app.tasks.dispatch worker --pool=solo --loglevel=info
```

### On Mac / Linux / WSL

**Window 1 (Website & API):**
```bash
set -a && . ./.env && set +a
gunicorn -k gthread --threads 100 run:app -b 0.0.0.0:8000
```

**Window 2 (Rider Dispatch Worker):**
```bash
set -a && . ./.env && set +a
celery -A app.tasks.dispatch worker --loglevel=info
```

---

## Using the App

Once both windows are running, open these links in your browser:

- **Live Order Tracker:** http://127.0.0.1:8000/
- **API Playground (for testing requests):** http://127.0.0.1:8000/docs

### Demo Accounts (for local testing only)
After running `python -m scripts.seed`, you can log in with any of these emails using the password **`Test@1234`**:
- `customer@tomato.test` — places and tracks orders
- `restaurant@tomato.test` — accepts orders and marks them ready
- `rider@tomato.test` — shares location and delivers orders
- `admin@tomato.test` — full access

*(Note: Never use these demo accounts on a live public website because the password is listed here.)*

---

## Quick Health Check (Optional)

Want to verify everything works automatically? Run:
```bash
pip install fakeredis
python tests/smoke_test.py
```

---

## Settings Explained (`.env`)

| Setting | What it does in simple terms |
|---|---|
| `DATABASE_URL` | Where orders and users are saved (a local file by default, or an online Neon database) |
| `REDIS_URL` | Address of the Redis service for live rider locations and updates |
| `JWT_SECRET` | A secret password used to sign user login tokens (make it 32+ random characters) |
| `WEBHOOK_SECRET` | A secret password to verify real payment notifications |
| `ENABLE_EVAL` | Set to `1` to allow quick test-user creation, or `0` to turn it off |
| `GROQ_API_KEY` | Optional AI key for smarter support replies (works with simple built-in rules if left blank) |
| `RADIUS_KM` | How far (in km) to search for nearby riders (default: `5`) |

---

## Folder Guide

```text
app/
  models/       Data tables (users, orders, rider offers)
  routes/       Web pages and API endpoints
  services/     ETA calculator, delay checker, and support helper
  tasks/        Background job that finds riders for ready orders
  templates/    HTML pages (order tracker and API docs)
  static/       Colors, layout, and live-update script
scripts/        Script to create demo users
tests/          Quick automated test
```
