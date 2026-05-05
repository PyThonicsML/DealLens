-- Allow users to update their own notes
create policy "Users update own notes" on public.deal_notes
  for update using (auth.uid() = user_id)
  with check (auth.uid() = user_id);
