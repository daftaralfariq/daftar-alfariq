-- ============================================================
-- سجل الدخول: مين فتح التطبيق بالكود واختار اسمه، إمتى، ومن أنهي جهاز
-- يتطبق بعد: schema.sql, photos.sql, emp_codes.sql, geo_attendance.sql, auth_security.sql, presence.sql
--
-- ده سجل للمدير بس (مش بوابة): كل دخول بيتسجل مرة واحدة، ونفس الاسم من نفس الجهاز
-- مش بيتكرر خلال 10 دقايق. مفيش أي حجب لأي حد.
-- ============================================================

create table if not exists public.app_logins (
  id bigserial primary key,
  team_id text not null,
  emp_id text not null,
  device_id text,
  at timestamptz not null default now()
);
create index if not exists app_logins_team_at on public.app_logins (team_id, at desc);
alter table public.app_logins enable row level security;
revoke all on public.app_logins from anon, authenticated;

create or replace function public.app_login_log(p_team text, p_code text, p_emp text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text; ok_emp boolean; recent boolean;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  if r = 'emp' then
    me := public._emp_for(p_team, p_code);
    if me is null or me <> p_emp then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  end if;
  -- المدير ليه سطر باسم 'manager' عشان دخوله يبان في السجل برضه
  if p_emp = 'manager' then
    if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  else
    select exists(
      select 1 from team_state t, jsonb_array_elements(coalesce(t.data->'employees','[]'::jsonb)) e
      where t.team_id = p_team and e->>'id' = p_emp
    ) into ok_emp;
    if not ok_emp then return jsonb_build_object('ok', false, 'error', 'no_emp'); end if;
  end if;

  -- نفس الاسم من نفس الجهاز خلال 10 دقايق = مش دخول جديد
  select exists(
    select 1 from public.app_logins
    where team_id = p_team and emp_id = p_emp
      and coalesce(device_id, '') = coalesce(p_device, '')
      and at > now() - interval '10 minutes'
  ) into recent;
  if recent then return jsonb_build_object('ok', true, 'logged', false); end if;

  insert into public.app_logins(team_id, emp_id, device_id, at) values (p_team, p_emp, p_device, now());
  delete from public.app_logins where team_id = p_team and at < now() - interval '30 days';
  return jsonb_build_object('ok', true, 'logged', true);
end $$;

grant execute on function public.app_login_log(text, text, text, text) to anon;

-- app_get: المدير بياخد ملخص الدخول (النهارده + الأسبوع) — أسماء وعدد وأجهزة
drop function if exists public.app_get(text, text, text);
create or replace function public.app_get(p_team text, p_code text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare
  r text; d jsonb; u timestamptz; me text;
  c_today date; c_week_start date;
  t_from timestamptz; w_from timestamptz;
  today_rows jsonb; week_rows jsonb;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  select data, updated_at into d, u from team_state where team_id = p_team;
  d := coalesce(d, '{}'::jsonb);
  if r = 'emp' then
    me := public._emp_for(p_team, p_code);
    d := jsonb_build_object(
      'employees', coalesce((select jsonb_agg(e) from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) e where e->>'id' = me), '[]'::jsonb),
      'team_schedule', coalesce((select jsonb_agg(jsonb_build_object('id', e->>'id', 'name', e->>'name', 'role', e->>'role', 'dept', e->>'dept', 'schedule', coalesce(e->'schedule','[]'::jsonb))) from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) e), '[]'::jsonb),
      'leaves', coalesce((select jsonb_agg(l) from jsonb_array_elements(coalesce(d->'leaves','[]'::jsonb)) l where l->>'empId' = me), '[]'::jsonb),
      'meta', coalesce(d->'meta','{}'::jsonb)
    );
  elsif r = 'manager' then
    c_today := (now() at time zone 'Africa/Cairo')::date;
    c_week_start := c_today - (extract(dow from c_today)::int);   -- الأحد بداية الأسبوع
    t_from := (c_today::timestamp at time zone 'Africa/Cairo');
    w_from := (c_week_start::timestamp at time zone 'Africa/Cairo');

    select coalesce(jsonb_agg(jsonb_build_object(
             'id', emp_id, 'n', cnt, 'first', first_at, 'last', last_at,
             'devices', coalesce(devs, '[]'::jsonb))), '[]'::jsonb) into today_rows
    from (
      select emp_id, count(*) as cnt, min(at) as first_at, max(at) as last_at,
             jsonb_agg(distinct device_id) filter (where device_id is not null) as devs
      from public.app_logins
      where team_id = p_team and at >= t_from
      group by emp_id
    ) s;

    select coalesce(jsonb_agg(jsonb_build_object(
             'id', emp_id, 'n', cnt, 'first', first_at, 'last', last_at,
             'devices', coalesce(devs, '[]'::jsonb))), '[]'::jsonb) into week_rows
    from (
      select emp_id, count(*) as cnt, min(at) as first_at, max(at) as last_at,
             jsonb_agg(distinct device_id) filter (where device_id is not null) as devs
      from public.app_logins
      where team_id = p_team and at >= w_from
      group by emp_id
    ) s;

    d := d || jsonb_build_object(
      'emp_codes', coalesce((select jsonb_object_agg(emp_id, jsonb_build_object('disabled', disabled, 'len', code_len)) from emp_codes where team_id = p_team), '{}'::jsonb),
      'presence', coalesce((select jsonb_agg(jsonb_build_object('id', emp_id, 'inside', inside, 'age', extract(epoch from (now() - at))::int)) from public.presence where team_id = p_team and at > now() - interval '2 hours'), '[]'::jsonb),
      'logins', jsonb_build_object('today', today_rows, 'week', week_rows, 'today_start', t_from, 'week_start', w_from)
    );
  end if;
  return jsonb_build_object('ok', true, 'role', r, 'emp_id', public._emp_for(p_team, p_code), 'data', d, 'updated_at', u);
end $$;

grant execute on function public.app_get(text, text, text) to anon;
