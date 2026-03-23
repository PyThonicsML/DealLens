-- Migration: Create company_profiles table for PDF branding
-- Run this in the Supabase SQL Editor (Dashboard → SQL → New Query)

-- 1. Create the table
CREATE TABLE IF NOT EXISTS company_profiles (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     uuid UNIQUE NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    company_name text,
    logo_url    text,
    phone       text,
    email       text,
    website     text,
    tagline     text,
    created_at  timestamptz NOT NULL DEFAULT now(),
    updated_at  timestamptz NOT NULL DEFAULT now()
);

-- 2. Enable RLS
ALTER TABLE company_profiles ENABLE ROW LEVEL SECURITY;

-- 3. Policy: users can only see/edit their own profile
CREATE POLICY "users_own_profile" ON company_profiles
    FOR ALL
    USING (user_id = auth.uid())
    WITH CHECK (user_id = auth.uid());

-- 4. Auto-update updated_at trigger
CREATE OR REPLACE FUNCTION update_company_profile_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER company_profiles_updated_at
    BEFORE UPDATE ON company_profiles
    FOR EACH ROW EXECUTE FUNCTION update_company_profile_updated_at();

-- 5. Storage bucket for company logos
-- NOTE: Create the bucket manually in Supabase Dashboard → Storage → New Bucket
-- Name: company-logos, Public: ON
-- Then run these storage policies:

-- Allow authenticated users to upload to their own folder
CREATE POLICY "user_logo_upload" ON storage.objects
    FOR INSERT TO authenticated
    WITH CHECK (bucket_id = 'company-logos' AND auth.uid()::text = (storage.foldername(name))[1]);

-- Allow public read (logos need to be visible in PDFs without auth)
CREATE POLICY "user_logo_read" ON storage.objects
    FOR SELECT TO public
    USING (bucket_id = 'company-logos');

-- Allow users to update/delete their own logos
CREATE POLICY "user_logo_update" ON storage.objects
    FOR UPDATE TO authenticated
    USING (bucket_id = 'company-logos' AND auth.uid()::text = (storage.foldername(name))[1]);

CREATE POLICY "user_logo_delete" ON storage.objects
    FOR DELETE TO authenticated
    USING (bucket_id = 'company-logos' AND auth.uid()::text = (storage.foldername(name))[1]);
