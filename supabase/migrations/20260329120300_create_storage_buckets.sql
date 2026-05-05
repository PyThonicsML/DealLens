-- Create property-photos and company-logos storage buckets
-- (deal-documents bucket is created in 20260329120100_create_deal_documents_bucket.sql)

-- 1. property-photos bucket: deal hero images, lightbox gallery
insert into storage.buckets (id, name, public, file_size_limit)
values ('property-photos', 'property-photos', true, 10485760)  -- 10 MB
on conflict (id) do nothing;

-- Storage RLS: authenticated users can upload to their own folder
create policy "Users upload own property photos" on storage.objects
  for insert with check (
    bucket_id = 'property-photos'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

create policy "Users delete own property photos" on storage.objects
  for delete using (
    bucket_id = 'property-photos'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

-- Public read on property-photos (bucket is public anyway, this is explicit)
create policy "Public read property photos" on storage.objects
  for select using (bucket_id = 'property-photos');

-- 2. company-logos bucket: branded PDF exports
insert into storage.buckets (id, name, public, file_size_limit)
values ('company-logos', 'company-logos', true, 5242880)  -- 5 MB
on conflict (id) do nothing;

create policy "Users upload own company logo" on storage.objects
  for insert with check (
    bucket_id = 'company-logos'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

create policy "Users update own company logo" on storage.objects
  for update using (
    bucket_id = 'company-logos'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

create policy "Users delete own company logo" on storage.objects
  for delete using (
    bucket_id = 'company-logos'
    and auth.uid()::text = (storage.foldername(name))[1]
  );

create policy "Public read company logos" on storage.objects
  for select using (bucket_id = 'company-logos');
