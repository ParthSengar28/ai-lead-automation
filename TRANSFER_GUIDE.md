# Running LeadFlow on Another Laptop

## The Database Question

This is the most important thing to understand before transferring.

Your leads, emails, and activity history are stored in a database.
Where that database lives depends on which option you chose in backend/.env:

```
DATABASE_URL=sqlite:///./leads.db          → stored on THIS laptop only
DATABASE_URL=postgresql://...supabase...   → stored in the cloud, shared everywhere
```

---

## Option A — Supabase (Recommended — free cloud database)

With this option, BOTH laptops connect to the same database on the internet.
Add a lead on laptop 1 → instantly visible on laptop 2. No manual syncing ever.

### How to set up Supabase (5 minutes, free)

1. Go to https://supabase.com → Sign up → New Project
2. Give it a name (e.g. "kahaanihaus-leads") → set a database password → Create
3. Wait ~2 minutes for it to provision
4. Go to: Project Settings → Database → Connection string → URI
5. Copy the connection string — looks like:
   postgresql://postgres:yourpassword@db.abcxyz.supabase.co:5432/postgres
6. In backend/.env on BOTH laptops, set:
   DATABASE_URL=postgresql://postgres:yourpassword@db.abcxyz.supabase.co:5432/postgres

That's it. Both laptops now share all data automatically.

The free Supabase plan gives you:

- 500 MB storage (thousands of leads)
- 2 GB bandwidth per month
- No credit card required

---

## Option B — Manual SQLite Transfer

Use this if you only occasionally switch laptops and don't want to set up Supabase.

### Export from current laptop

If running with Docker:
docker cp leadflow-backend:/app/data/leads.db ./leads_backup.db

If running locally (without Docker):
Copy: d:\AI-lead-automation\backend\leads.db

### Import on new laptop

1. Copy the project folder to the new laptop
2. Copy leads_backup.db to the new laptop
3. Start the app:
   docker-compose up -d
4. Restore the database:
   docker cp .\leads_backup.db leadflow-backend:/app/data/leads.db
   docker-compose restart backend
5. Open http://localhost — all your leads are there

Important: If you add leads on both laptops separately, you will have two
out-of-sync databases. You would need to merge them manually.
Use Supabase to avoid this problem entirely.

---

## Running the app on a new laptop

Requirements: Only Docker Desktop (https://docker.com/products/docker-desktop)
No Python, Node.js, or any other install needed.

Steps:

1. Copy the AI-lead-automation folder to the new laptop
2. Create backend/.env with your API keys (see backend/.env.example)
3. Open a terminal in the AI-lead-automation folder
4. Run: docker-compose up --build
5. Open: http://localhost

First run takes 3-5 minutes (builds images).
Every run after that: under 30 seconds.

---

## Daily commands

Start: docker-compose up
Start background: docker-compose up -d
Stop: docker-compose down
View logs: docker-compose logs -f
Rebuild after code changes: docker-compose up --build

---

## What is in the Docker volume vs Supabase

                    SQLite + Docker Volume    Supabase PostgreSQL
                    ─────────────────────     ───────────────────

Stored on: Your laptop Supabase cloud servers
Survives Docker Yes (named volume) Yes (always)
restart:
Visible on No (manual copy needed) Yes (automatic)
other laptops:
Backup needed: Yes (manual) Supabase auto-backups
Free: Yes Yes (500MB)
Internet needed: No Yes
