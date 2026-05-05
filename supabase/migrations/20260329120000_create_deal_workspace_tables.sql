-- Deal Workspace: documents + notes tables

-- 1. deal_documents table
create table if not exists public.deal_documents (
  id uuid primary key default gen_random_uuid(),
  deal_id uuid not null references public.deals(deal_id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  filename text not null,
  file_type text not null,
  file_size bigint not null,
  storage_path text not null,
  uploaded_at timestamptz not null default now()
);

alter table public.deal_documents enable row level security;

create policy "Users see own docs" on public.deal_documents
  for select using (auth.uid() = user_id);
create policy "Users insert own docs" on public.deal_documents
  for insert with check (auth.uid() = user_id);
create policy "Users delete own docs" on public.deal_documents
  for delete using (auth.uid() = user_id);

create index if not exists idx_deal_documents_deal_id
  on public.deal_documents (deal_id, uploaded_at desc);

-- 2. deal_notes table
create table if not exists public.deal_notes (
  id uuid primary key default gen_random_uuid(),
  deal_id uuid not null references public.deals(deal_id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  content text not null,
  created_at timestamptz not null default now()
);

alter table public.deal_notes enable row level security;

create policy "Users see own notes" on public.deal_notes
  for select using (auth.uid() = user_id);
create policy "Users insert own notes" on public.deal_notes
  for insert with check (auth.uid() = user_id);
create policy "Users delete own notes" on public.deal_notes
  for delete using (auth.uid() = user_id);

create index if not exists idx_deal_notes_deal_id
  on public.deal_notes (deal_id, created_at desc);
