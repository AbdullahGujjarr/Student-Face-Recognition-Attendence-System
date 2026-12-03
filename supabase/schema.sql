-- Face Recognition Attendance System - Supabase schema
-- Run this once in the Supabase SQL editor of a new project.
-- Then create a user (Authentication -> Users -> Add user) and make it an admin:
--   insert into public.app_admins (user_id)
--   select id from auth.users where email = 'admin@yourcollege.edu';

-- Admin allowlist: only users listed here can use the app's data
create table public.app_admins (
  user_id uuid primary key references auth.users(id) on delete cascade,
  created_at timestamptz not null default now()
);
alter table public.app_admins enable row level security;
create policy "admins can see own admin row" on public.app_admins
  for select to authenticated using (user_id = (select auth.uid()));

create or replace function public.is_admin()
returns boolean
language sql
stable
security invoker
set search_path = ''
as $$
  select exists (select 1 from public.app_admins where user_id = (select auth.uid()));
$$;
revoke execute on function public.is_admin() from public, anon;
grant execute on function public.is_admin() to authenticated;

-- Students
create table public.student (
  student_id   integer primary key,
  dep          text not null,
  course       text,
  year         text,
  semester     text,
  name         text not null,
  division     text,
  roll         text,
  gender       text,
  dob          text,
  email        text,
  phone        text,
  address      text,
  teacher      text,
  photo_sample text,
  created_at   timestamptz not null default now()
);
alter table public.student enable row level security;
create policy "admins manage students" on public.student
  for all to authenticated using ((select public.is_admin())) with check ((select public.is_admin()));

-- Attendance (one row per student per day)
create table public.attendance (
  id          bigint generated always as identity primary key,
  student_id  integer not null references public.student(student_id) on delete cascade,
  day         date not null default (now() at time zone 'Asia/Karachi')::date,
  marked_at   timestamptz not null default now(),
  status      text not null default 'Present',
  unique (student_id, day)
);
create index attendance_day_idx on public.attendance(day);
alter table public.attendance enable row level security;
create policy "admins manage attendance" on public.attendance
  for all to authenticated using ((select public.is_admin())) with check ((select public.is_admin()));

-- Private storage buckets: face photos and trained faceprints
insert into storage.buckets (id, name, public, file_size_limit)
values ('faces', 'faces', false, 5242880),
       ('models', 'models', false, 52428800);

create policy "admins read face/model files" on storage.objects
  for select to authenticated using (bucket_id in ('faces','models') and (select public.is_admin()));
create policy "admins upload face/model files" on storage.objects
  for insert to authenticated with check (bucket_id in ('faces','models') and (select public.is_admin()));
create policy "admins update face/model files" on storage.objects
  for update to authenticated using (bucket_id in ('faces','models') and (select public.is_admin()));
create policy "admins delete face/model files" on storage.objects
  for delete to authenticated using (bucket_id in ('faces','models') and (select public.is_admin()));
