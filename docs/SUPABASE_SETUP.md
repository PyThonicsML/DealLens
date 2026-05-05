# Supabase Setup — Provisioning a Fresh Backend

This guide walks you (or future-you) through provisioning a brand-new Supabase project so the rest of the stack (FastAPI backend + Next.js frontend) can talk to it. After this, the app should run end-to-end.

Estimated time: **~30 minutes** if you've never touched Supabase before, **~10 minutes** if you have.

---

## What you'll end up with

- A new Supabase project (free tier is fine for development)
- All required tables (`deals`, `deal_documents`, `deal_notes`, `company_profiles`)
- Row-Level Security (RLS) policies on every table
- Three storage buckets: `deal-documents`, `property-photos`, `company-logos`
- Auth configured for email/password sign-in
- Environment variables wired into both `backend/` and `frontend/`

---

## 1. Create the Supabase project

1. Go to <https://supabase.com> and sign in (or sign up).
2. Click **New project**.
3. Fill in:
   - **Name:** anything (`deallens-dev`, `my-deallens`, etc.)
   - **Database Password:** generate a strong one and save it — you'll need it for direct SQL access
   - **Region:** pick the closest one to where your backend will run
   - **Pricing Plan:** Free is fine to start
4. Click **Create new project** and wait ~2 minutes for provisioning.

---

## 2. Grab your credentials

Once the project is provisioned, open it and go to **Project Settings → API**.

Copy these four values somewhere safe (you'll paste them into `.env` files in step 5):

| Setting | What to copy | Goes into |
|---|---|---|
| Project URL | `https://<your-ref>.supabase.co` | `SUPABASE_URL` (backend) and `NEXT_PUBLIC_SUPABASE_URL` (frontend) |
| Project API keys → `anon` `public` | The long JWT string starting `eyJ...` | `SUPABASE_ANON_KEY` (backend) and `NEXT_PUBLIC_SUPABASE_ANON_KEY` (frontend) |
| Project API keys → `service_role` `secret` | The other long JWT string | `SUPABASE_SERVICE_ROLE_KEY` (backend) — **never expose to browser** |
| JWT Settings → JWT Secret | The shorter base64 string | `SUPABASE_JWT_SECRET` (backend) |

> The `service_role` key bypasses RLS. Never put it in the frontend, never commit it.

---

## 3. Run the migrations

You have two options. Pick one.

### Option A — Supabase CLI (recommended)

Install the CLI if you don't already have it:

```bash
brew install supabase/tap/supabase     # macOS
# or: see https://supabase.com/docs/guides/local-development/cli/getting-started
```

Then from the repo root:

```bash
# Authenticate and link to your project
supabase login
supabase link --project-ref <your-project-ref>

# Push every SQL migration in supabase/migrations/ to your remote project
supabase db push
```

That's it. The CLI applies migrations in timestamp order, so all four migrations (`20260329120000` through `20260329120300`) run in sequence.

### Option B — Manual paste in the SQL Editor

If you don't want to install the CLI:

1. In your Supabase dashboard, click **SQL Editor** in the left sidebar.
2. Open `supabase/migrations/20260329120000_create_deal_workspace_tables.sql` from this repo.
3. Paste its contents into a new SQL Editor query and click **Run**.
4. Repeat for the remaining three migrations, in order:
   - `20260329120100_create_deal_documents_bucket.sql`
   - `20260329120200_add_notes_update_policy.sql`
   - `20260329120300_create_storage_buckets.sql`

> The first migration (`20260329120000`) assumes a `public.deals` table already exists. If you're starting from a clean project, you'll need to create it first. See "Bootstrapping the deals table" at the bottom of this doc.

---

## 4. Verify storage buckets

After the migrations run, go to **Storage** in the Supabase dashboard. You should see three buckets:

- `deal-documents` — private, 25 MB file limit
- `property-photos` — public, 10 MB limit
- `company-logos` — public, 5 MB limit

If any are missing, re-run the relevant migration manually.

---

## 5. Configure auth

In the Supabase dashboard, **Authentication → Providers**:

- **Email:** ensure it's enabled (default)
- Decide whether to require email confirmation. For local dev, you can disable it under **Authentication → Settings → "Confirm email"**.

In **Authentication → URL Configuration**:

- **Site URL:** `http://localhost:3000` for local dev, or your deployed frontend URL
- **Redirect URLs:** add both `http://localhost:3000` and any deployed URL (Vercel, etc.)

> The backend verifies JWTs using either JWKS (for asymmetric ES256 keys, the modern Supabase default) or the symmetric HS256 shared secret as fallback. You don't need to configure this — it just works once `SUPABASE_URL` and `SUPABASE_JWT_SECRET` are set in the backend `.env`.

---

## 6. Wire environment variables

### Backend

```bash
cp backend/.env.example backend/.env
```

Edit `backend/.env` and fill in:

```
SUPABASE_URL=https://<your-ref>.supabase.co
SUPABASE_ANON_KEY=<the anon JWT>
SUPABASE_JWT_SECRET=<the JWT secret>
SUPABASE_SERVICE_ROLE_KEY=<the service_role JWT>
ENVIRONMENT=development
DEV_BYPASS_AUTH=false
```

### Frontend

```bash
cp frontend/.env.example frontend/.env.local
```

Edit `frontend/.env.local` and fill in:

```
NEXT_PUBLIC_SUPABASE_URL=https://<your-ref>.supabase.co
NEXT_PUBLIC_SUPABASE_ANON_KEY=<the anon JWT>
NEXT_PUBLIC_API_URL=http://localhost:8001
```

---

## 7. Run it end-to-end

```bash
# Terminal 1 — backend
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001

# Terminal 2 — frontend
cd frontend
npm install
npm run dev
```

Open <http://localhost:3000>, click **Sign up**, create an account, and try creating a deal. If the calculation runs and returns numbers, you're done.

---

## Bootstrapping the `deals` table

The migrations in `supabase/migrations/` assume `public.deals` exists. It was created in an earlier dashboard-only step that predates this repo's migration history. If you're starting from a clean project, run this SQL once before the other migrations:

```sql
create table public.deals (
  deal_id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  title text not null,
  address text,
  status text default 'active' not null,
  proforma_data jsonb default '{}'::jsonb not null,
  created_at timestamptz default now() not null,
  updated_at timestamptz default now() not null
);

alter table public.deals enable row level security;

create policy "Users see own deals" on public.deals
  for select using (auth.uid() = user_id);
create policy "Users insert own deals" on public.deals
  for insert with check (auth.uid() = user_id);
create policy "Users update own deals" on public.deals
  for update using (auth.uid() = user_id);
-- intentionally no DELETE policy — soft-delete only via status='deleted'

-- Block hard deletes at the DB level (audit-trail protection)
create function public.block_deal_hard_delete()
returns trigger language plpgsql as $$
begin
  raise exception 'hard delete blocked: use status=''deleted'' instead';
end;
$$;

create trigger deals_block_hard_delete
  before delete on public.deals
  for each row execute function public.block_deal_hard_delete();

create index idx_deals_user_id on public.deals (user_id, created_at desc);
```

The `company_profiles` table (used by the optional Settings page) is similarly dashboard-bootstrapped. If you want company branding on PDF exports, see the schema in `backend/app/api/routes/profile.py` — it should be straightforward to derive a migration from the column references there.

---

## Pausing or deleting your project

When you're done with development and want to stop paying:

- **Pause** (free, fully restorable): **Project Settings → General → Pause project**. Data is retained per Supabase's free-tier retention window.
- **Delete** (irreversible): same page, **Delete project**. Use only when you're sure.

To revive a paused project later, click **Restore** in the same place. The project URL and keys stay the same.

---

## Troubleshooting

- **`/calculate` returns 401:** Your `SUPABASE_JWT_SECRET` doesn't match the project's. Re-copy from the dashboard.
- **Storage uploads fail with "bucket not found":** Re-run `20260329120100` and `20260329120300`.
- **Login redirects to a localhost URL after deploy:** Update **Authentication → URL Configuration → Site URL** to your deployed frontend URL.
- **`relation "public.deals" does not exist`:** You skipped the bootstrap SQL. Run it from the section above.
