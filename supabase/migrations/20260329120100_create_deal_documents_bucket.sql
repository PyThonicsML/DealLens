-- Create deal-documents storage bucket
insert into storage.buckets (id, name, public, file_size_limit)
values ('deal-documents', 'deal-documents', false, 26214400)
on conflict (id) do nothing;

-- Storage RLS: users can upload to their own folder
create policy "Users upload own docs" on storage.objects
  for insert with check (
    bucket_id = 'deal-documents'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

-- Storage RLS: users can read their own docs
create policy "Users read own docs" on storage.objects
  for select using (
    bucket_id = 'deal-documents'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

-- Storage RLS: users can delete their own docs
create policy "Users delete own docs" on storage.objects
  for delete using (
    bucket_id = 'deal-documents'
    and auth.uid()::text = (storage.foldername(name))[1]
  );
