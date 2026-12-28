-- ============================================================
-- نسخة احتياطية أسبوعية: صورة كاملة للبيانات في جدول خاص، بتتاخد لوحدها كل أسبوع
-- يتطبق بعد: locks.sql
-- اللي بيتحفظ: الموظفين بكل أيام الحضور، الإجازات وحالاتها، جدول الأسابيع، الملاحظات،
--              أيام التأكيد، والإعدادات (meta). أكواد الدخول (هاش) مش بتتحفظ — بتفضل زي ما هي.
-- ============================================================

create table if not exists public.app_backups (
  id bigserial primary key,
  team_id text not null,
  created_at timestamptz not null default now(),
  payload jsonb not null,
  bytes int
);
create index if not exists app_backups_team on public.app_backups (team_id, created_at desc);
alter table public.app_backups enable row level security;
revoke all on public.app_backups from anon, authenticated;

-- الصورة نفسها
create or replace function public.app_backup_snapshot(p_team text)
returns bigint language plpgsql security definer set search_path = public, extensions as $$
declare payload jsonb; nid bigint;
begin
  select jsonb_build_object(
    'saved_at', now(),
    'state', coalesce((select data from team_state where team_id = p_team), '{}'::jsonb),
    'notes', coalesce((select jsonb_agg(to_jsonb(n)) from public.app_notes n where n.team_id = p_team), '[]'::jsonb),
    'locks', coalesce((select jsonb_agg(to_jsonb(l)) from public.app_day_locks l where l.team_id = p_team), '[]'::jsonb)
  ) into payload;

  insert into public.app_backups(team_id, payload, bytes)
  values (p_team, payload, length(payload::text)) returning id into nid;

  -- آخر 8 نسخ بس لكل فريق
  delete from public.app_backups b
   where b.team_id = p_team
     and b.id not in (
       select id from public.app_backups where team_id = p_team order by created_at desc limit 8
     );
  return nid;
end $$;

-- نسخة دلوقتي (مدير) — نفس الدالة، بس بصلاحية الكود
create or replace function public.app_backup_now(p_team text, p_code text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; nid bigint;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  nid := public.app_backup_snapshot(p_team);
  return jsonb_build_object('ok', true, 'id', nid);
end $$;

-- قايمة النسخ (مدير)
create or replace function public.app_backup_list(p_team text, p_code text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; rows jsonb;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  select coalesce(jsonb_agg(jsonb_build_object('id', id, 'created_at', created_at, 'bytes', bytes) order by created_at desc), '[]'::jsonb)
    into rows from public.app_backups where team_id = p_team;
  return jsonb_build_object('ok', true, 'backups', rows);
end $$;

-- محتوى نسخة (مدير) — للتزيل كـ CSV
create or replace function public.app_backup_get(p_team text, p_code text, p_id bigint, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; p jsonb;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  select payload into p from public.app_backups where team_id = p_team and id = p_id;
  if p is null then return jsonb_build_object('ok', false, 'error', 'no_backup'); end if;
  return jsonb_build_object('ok', true, 'payload', p);
end $$;

-- الرجوع لنسخة (مدير) — بيرجّع البيانات والملاحظات وأيام التأكيد زي ما كانت
create or replace function public.app_backup_restore(p_team text, p_code text, p_id bigint, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; p jsonb;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  select payload into p from public.app_backups where team_id = p_team and id = p_id;
  if p is null then return jsonb_build_object('ok', false, 'error', 'no_backup'); end if;

  -- خد نسخة أمان قبل الرجوع، عشان الرجوع نفسه يبقى قابل للتراجع
  perform public.app_backup_snapshot(p_team);

  update team_state
     set data = coalesce(p->'state', '{}'::jsonb), updated_at = now()
   where team_id = p_team;

  delete from public.app_notes where team_id = p_team;
  insert into public.app_notes(id, team_id, emp_id, body, created_at, read_at)
  select (n->>'id')::bigint, p_team, n->>'emp_id', n->>'body',
         coalesce((n->>'created_at')::timestamptz, now()), (n->>'read_at')::timestamptz
  from jsonb_array_elements(coalesce(p->'notes', '[]'::jsonb)) n;

  delete from public.app_day_locks where team_id = p_team;
  insert into public.app_day_locks(team_id, day, locked_at, locked_by, reopened_at, reopened_by)
  select p_team, (l->>'day')::date, coalesce((l->>'locked_at')::timestamptz, now()),
         coalesce(l->>'locked_by', 'manager'), (l->>'reopened_at')::timestamptz, l->>'reopened_by'
  from jsonb_array_elements(coalesce(p->'locks', '[]'::jsonb)) l
  on conflict (team_id, day) do nothing;

  return jsonb_build_object('ok', true, 'restored', p_id);
end $$;

grant execute on function public.app_backup_now(text, text, text) to anon;
grant execute on function public.app_backup_list(text, text, text) to anon;
grant execute on function public.app_backup_get(text, text, bigint, text) to anon;
grant execute on function public.app_backup_restore(text, text, bigint, text) to anon;

-- جدولة أسبوعية جوه قاعدة البيانات (لو pg_cron متاح)
do $$
begin
  if exists (select 1 from pg_available_extensions where name = 'pg_cron') then
    create extension if not exists pg_cron;
    perform cron.unschedule('daftar-weekly-backup')
      where exists (select 1 from cron.job where jobname = 'daftar-weekly-backup');
    perform cron.schedule('daftar-weekly-backup', '0 0 * * 0',
      $cron$ select public.app_backup_snapshot(team_id) from public.team_state $cron$);
  end if;
exception when others then
  raise notice 'pg_cron not scheduled: %', sqlerrm;
end $$;
