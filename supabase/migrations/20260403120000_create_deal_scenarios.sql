-- Deal Scenarios: methodology comparison per deal

create table if not exists public.deal_scenarios (
  id uuid primary key default gen_random_uuid(),
  deal_id uuid not null references public.deals(deal_id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  name text not null,
  preset text,
  model_settings jsonb not null,
  result_cache jsonb,
  proforma_hash text,
  created_at timestamptz not null default now()
);

alter table public.deal_scenarios enable row level security;

create policy "Users see own scenarios" on public.deal_scenarios
  for select using (auth.uid() = user_id);
create policy "Users insert own scenarios" on public.deal_scenarios
  for insert with check (auth.uid() = user_id);
create policy "Users delete own scenarios" on public.deal_scenarios
  for delete using (auth.uid() = user_id);

create index if not exists idx_deal_scenarios_deal_id
  on public.deal_scenarios (deal_id, created_at desc);
