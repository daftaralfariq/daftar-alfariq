-- ============================================================
-- متابعة الجدول: مين وصله ومين فتح ومين لسه
-- 1) جدول فتحات الجدول (سطر لكل موظف في كل أسبوع)
-- 2) جدول وقت نشر كل أسبوع
-- 3) دوال: تسجيل فتح / تسجيل نشر / قراءة الصورة للمدير
-- مفيش أي ادعاء بوصول الإشعار نفسه: push مش بيتأكد منه. اللي بنعرفه:
-- اشتراك الإشعارات موجود على السيرفر ولا لأ، والجدول اتفتح ولا لأ، وآخر فتح للتطبيق.
-- ============================================================

create table if not exists public.sched_views (
  team_id    text not null,
  emp_id     text not null,
  week_start date not null,
  first_at   timestamptz not null default now(),
  last_at    timestamptz not null default now(),
  opens      int not null default 1,
  primary key (team_id, emp_id, week_start)
);
alter table public.sched_views enable row level security;
revoke all on public.sched_views from anon, authenticated;

create table if not exists public.sched_publish (
  team_id    text not null,
  week_start date not null,
  at         timestamptz not null default now(),
  primary key (team_id, week_start)
);
alter table public.sched_publish enable row level security;
revoke all on public.sched_publish from anon, authenticated;

-- الموظف بيسجّل إنه فتح جدول أسبوع معيّن (سطر واحد لكل موظف/أسبوع، بيتحدّث)
create or replace function public.app_sched_view(p_team text, p_code text, p_emp text, p_week date, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r = 'emp' then
    me := public._emp_for(p_team, p_code);
    if me is null or me <> p_emp then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  end if;
  if p_emp is null or p_emp = '' or p_week is null then return jsonb_build_object('ok', false, 'error', 'bad_args'); end if;
  insert into public.sched_views(team_id, emp_id, week_start)
  values (p_team, p_emp, p_week)
  on conflict (team_id, emp_id, week_start)
  do update set last_at = now(), opens = public.sched_views.opens + 1;
  return jsonb_build_object('ok', true);
end $$;
grant execute on function public.app_sched_view(text, text, text, date, text) to anon;

-- المدير بيسجّل إنه نشر جدول أسبوع (بيتسجل مع إشعار «جدول جديد»)
create or replace function public.app_sched_publish(p_team text, p_code text, p_week date, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  insert into public.sched_publish(team_id, week_start, at)
  values (p_team, p_week, now())
  on conflict (team_id, week_start) do update set at = now();
  return jsonb_build_object('ok', true);
end $$;
grant execute on function public.app_sched_publish(text, text, date, text) to anon;

-- المدير بيقرا الصورة لأسبوع: اشتراك الإشعارات، فتح الجدول، آخر فتح للتطبيق
create or replace function public.app_sched_reach(p_team text, p_code text, p_week date, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; out_rows jsonb; pub timestamptz;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;

  select sp.at into pub from public.sched_publish sp where sp.team_id = p_team and sp.week_start = p_week;

  select coalesce(jsonb_agg(jsonb_build_object(
           'id', e->>'id',
           'name', e->>'name',
           'notif', exists(select 1 from public.push_subs s where s.team_id = p_team and s.emp_id = e->>'id' and s.gone_at is null),
           'view_first', v.first_at,
           'view_last', v.last_at,
           'view_opens', coalesce(v.opens, 0),
           'last_open', (select max(l.at) from public.app_logins l where l.team_id = p_team and l.emp_id = e->>'id'),
           'recv_at', (select max(r.at) from public.push_receipts r
                        join public.push_subs s2 on s2.team_id = p_team and s2.emp_id = e->>'id' and s2.device_id = r.device_id
                       where r.team_id = p_team and r.at >= coalesce(pub, now() - interval '7 days')),
           'in_at',  (select max(pr.at) from public.presence pr
                       where pr.team_id = p_team and pr.emp_id = e->>'id' and pr.inside
                         and pr.at >= (((now() at time zone 'Africa/Cairo')::date)::timestamp at time zone 'Africa/Cairo')),
           'out_at', (select max(pr.at) from public.presence pr
                       where pr.team_id = p_team and pr.emp_id = e->>'id' and not pr.inside
                         and pr.at >= (((now() at time zone 'Africa/Cairo')::date)::timestamp at time zone 'Africa/Cairo')),
           'att',     coalesce(e->'att'->>to_char((now() at time zone 'Africa/Cairo')::date, 'YYYY-MM-DD'), ''),
           'att_src', coalesce(e->'attSrc'->>to_char((now() at time zone 'Africa/Cairo')::date, 'YYYY-MM-DD'), ''),
           'att_at',  e->'attAt'->>to_char((now() at time zone 'Africa/Cairo')::date, 'YYYY-MM-DD'),
           'inside_now', (select pr.inside from public.presence pr
                       where pr.team_id = p_team and pr.emp_id = e->>'id'
                       order by pr.at desc limit 1)
         ) order by e->>'name'), '[]'::jsonb)
    into out_rows
    from public.team_state t
    cross join lateral jsonb_array_elements(coalesce(t.data->'employees', '[]'::jsonb)) e
    left join public.sched_views v on v.team_id = p_team and v.emp_id = e->>'id' and v.week_start = p_week
   where t.team_id = p_team;

  return jsonb_build_object('ok', true, 'week', p_week, 'published_at', pub, 'rows', out_rows);
end $$;
grant execute on function public.app_sched_reach(text, text, date, text) to anon;
