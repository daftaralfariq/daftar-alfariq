-- ============================================================
-- أمان الأكواد: قفل للجهاز اللي بيغلط + سقف للفريق كله
-- يتطبق بعد: schema.sql, photos.sql, emp_codes.sql, geo_attendance.sql
--
-- القواعد:
--   1) الجهاز الواحد: 10 محاولات كود غلط في 10 دقايق => قفل 60 ثانية للجهاز ده بس.
--   2) الفريق كله (سقف أمان): 50 محاولة غلط في 10 دقايق => وقفة دقيقتين للجميع.
--   3) أي كود صح بيصفّر عداد الجهاز. عدّاد الفريق مبيتصفّرش بالكود الصح
--      (عشان حد معاه كود سليم ميقدرش يمسح آثار محاولات غيره)، بيتصفّر بانتهاء النافذة.
--   4) اللي داخل خلاص على جهاز تاني مبيتأثرش بمحاولات جهاز غيره: كل نداء بكود صح
--      بيعدّي، والقفل بيخص الجهاز اللي بيغلط بس.
--   5) كل الدوال بتاخد p_device اختياري، فالصفحة القديمة (من غير جهاز) لسه شغالة.
-- ============================================================

alter table public.emp_codes add column if not exists code_len int;

-- عدّاد الفريق (سقف الأمان)
create table if not exists public.auth_throttle (
  team_id text primary key,
  fails int not null default 0,
  window_start timestamptz not null default now(),
  locked_until timestamptz,
  updated_at timestamptz not null default now()
);
alter table public.auth_throttle enable row level security;
revoke all on public.auth_throttle from anon, authenticated;

-- عدّاد كل جهاز
create table if not exists public.auth_device_throttle (
  team_id text not null,
  device_id text not null,
  fails int not null default 0,
  window_start timestamptz not null default now(),
  locked_until timestamptz,
  updated_at timestamptz not null default now(),
  primary key (team_id, device_id)
);
alter table public.auth_device_throttle enable row level security;
revoke all on public.auth_device_throttle from anon, authenticated;

-- هل فيه قفل شغال (للفريق أو للجهاز ده)؟
drop function if exists public._locked(text);
create or replace function public._locked(p_team text, p_device text default null)
returns boolean language sql security definer set search_path = public, extensions as $$
  select coalesce((select locked_until > now() from public.auth_throttle where team_id = p_team), false)
      or (p_device is not null and coalesce((select locked_until > now() from public.auth_device_throttle
             where team_id = p_team and device_id = p_device), false));
$$;

-- التحقق من الكود + العدّ والقفل
drop function if exists public._role_for(text, text);
create or replace function public._role_for(p_team text, p_code text, p_device text default null)
returns text language plpgsql security definer set search_path = public, extensions as $$
declare
  c record;
  v_t_fails int;
  v_t_lock timestamptz;
  v_d_fails int;
  v_d_lock timestamptz;
  me text;
begin
  if p_code is null or length(btrim(p_code)) < 4 then return null; end if;

  -- سقف الفريق شغال؟
  select fails, locked_until into v_t_fails, v_t_lock from public.auth_throttle where team_id = p_team;
  if v_t_lock is not null and v_t_lock > now() then return null; end if;

  -- الجهاز ده مقفول؟
  if p_device is not null then
    select fails, locked_until into v_d_fails, v_d_lock
      from public.auth_device_throttle where team_id = p_team and device_id = p_device;
    if v_d_lock is not null and v_d_lock > now() then return null; end if;
  end if;

  select * into c from public.team_codes where team_id = p_team;
  if found then
    if extensions.crypt(btrim(p_code), c.manager_hash) = c.manager_hash then
      if p_device is not null then
        update public.auth_device_throttle set fails = 0, window_start = now(), locked_until = null, updated_at = now()
          where team_id = p_team and device_id = p_device and (fails > 0 or locked_until is not null);
      end if;
      return 'manager';
    end if;
    if public._staff_on(p_team) and extensions.crypt(btrim(p_code), c.staff_hash) = c.staff_hash then
      if p_device is not null then
        update public.auth_device_throttle set fails = 0, window_start = now(), locked_until = null, updated_at = now()
          where team_id = p_team and device_id = p_device and (fails > 0 or locked_until is not null);
      end if;
      return 'staff';
    end if;
  end if;

  me := public._emp_for(p_team, p_code);
  if me is not null then
    update public.emp_codes set code_len = length(btrim(p_code))
      where team_id = p_team and emp_id = me
        and (code_len is null or code_len <> length(btrim(p_code)));
    if p_device is not null then
      update public.auth_device_throttle set fails = 0, window_start = now(), locked_until = null, updated_at = now()
        where team_id = p_team and device_id = p_device and (fails > 0 or locked_until is not null);
    end if;
    return 'emp';
  end if;

  -- كود غلط: عدّ على الجهاز
  if p_device is not null then
    insert into public.auth_device_throttle(team_id, device_id, fails, window_start, updated_at)
    values (p_team, p_device, 1, now(), now())
    on conflict (team_id, device_id) do update set
      fails = case when public.auth_device_throttle.window_start > now() - interval '10 minutes'
                   then public.auth_device_throttle.fails + 1 else 1 end,
      window_start = case when public.auth_device_throttle.window_start > now() - interval '10 minutes'
                          then public.auth_device_throttle.window_start else now() end,
      updated_at = now()
    returning fails into v_d_fails;

    if v_d_fails >= 10 then
      update public.auth_device_throttle
        set locked_until = now() + interval '60 seconds', fails = 0, window_start = now(), updated_at = now()
        where team_id = p_team and device_id = p_device;
    end if;

    -- تنظيف صفوف الأجهزة القديمة (أكتر من يوم ومش مقفولة)
    delete from public.auth_device_throttle
      where team_id = p_team and window_start < now() - interval '1 day'
        and (locked_until is null or locked_until < now());
  end if;

  -- عدّ على الفريق كله (سقف الأمان)
  insert into public.auth_throttle(team_id, fails, window_start, updated_at)
  values (p_team, 1, now(), now())
  on conflict (team_id) do update set
    fails = case when public.auth_throttle.window_start > now() - interval '10 minutes'
                 then public.auth_throttle.fails + 1 else 1 end,
    window_start = case when public.auth_throttle.window_start > now() - interval '10 minutes'
                        then public.auth_throttle.window_start else now() end,
    updated_at = now()
  returning fails into v_t_fails;

  if v_t_fails >= 50 then
    update public.auth_throttle
      set locked_until = now() + interval '2 minutes', fails = 0, window_start = now(), updated_at = now()
      where team_id = p_team;
  end if;

  return null;
end $$;

-- app_get
drop function if exists public.app_get(text, text);
create or replace function public.app_get(p_team text, p_code text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; u timestamptz; me text;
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
    d := d || jsonb_build_object('emp_codes', coalesce((select jsonb_object_agg(emp_id, jsonb_build_object('disabled', disabled, 'len', code_len)) from emp_codes where team_id = p_team), '{}'::jsonb));
  end if;
  return jsonb_build_object('ok', true, 'role', r, 'emp_id', public._emp_for(p_team, p_code), 'data', d, 'updated_at', u);
end $$;

-- app_patch
drop function if exists public.app_patch(text, text, jsonb);
create or replace function public.app_patch(p_team text, p_code text, p_patch jsonb, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; u timestamptz; me text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;

  if (p_patch ? 'employees') or (p_patch ? 'employees_deleted') or (p_patch ? 'meta') then
    if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  end if;

  if r = 'emp' and p_patch ? 'leaves' then
    me := public._emp_for(p_team, p_code);
    p_patch := jsonb_set(p_patch, '{leaves}', coalesce((
      select jsonb_agg(jsonb_set(jsonb_set(l, '{empId}', to_jsonb(me), true), '{status}', to_jsonb('pending'::text), true))
      from jsonb_array_elements(p_patch->'leaves') l
    ), '[]'::jsonb), true);
  end if;

  select data into d from team_state where team_id = p_team for update;
  d := coalesce(d, '{}'::jsonb);

  if p_patch ? 'employees' then
    d := jsonb_set(d, '{employees}', public._merge_by_id(coalesce(d->'employees', '[]'::jsonb), p_patch->'employees'), true);
  end if;
  if p_patch ? 'employees_deleted' then
    d := jsonb_set(d, '{employees}', public._drop_ids(coalesce(d->'employees', '[]'::jsonb), p_patch->'employees_deleted'), true);
  end if;
  if p_patch ? 'leaves' then
    d := jsonb_set(d, '{leaves}', public._merge_by_id(coalesce(d->'leaves', '[]'::jsonb), p_patch->'leaves'), true);
  end if;
  if p_patch ? 'leaves_deleted' then
    d := jsonb_set(d, '{leaves}', public._drop_ids(coalesce(d->'leaves', '[]'::jsonb), p_patch->'leaves_deleted'), true);
  end if;
  if p_patch ? 'meta' then
    d := d || (p_patch->'meta');
  end if;

  insert into team_state(team_id, data, updated_at) values (p_team, d, now())
  on conflict (team_id) do update set data = excluded.data, updated_at = now()
  returning updated_at into u;

  return jsonb_build_object('ok', true, 'role', r, 'updated_at', u);
end $$;

-- app_emp_code: 6 أرقام على الأقل لأي كود جديد
drop function if exists public.app_emp_code(text, text, text, text, boolean);
create or replace function public.app_emp_code(p_team text, p_code text, p_emp text, p_new_code text, p_disabled boolean, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; has boolean; nc text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;

  nc := btrim(coalesce(p_new_code, ''));

  if p_new_code is null and p_disabled is null then
    delete from public.emp_codes where team_id = p_team and emp_id = p_emp;
  elsif nc <> '' then
    if nc !~ '^[0-9]+$' then return jsonb_build_object('ok', false, 'error', 'code_digits'); end if;
    if length(nc) < 6 then return jsonb_build_object('ok', false, 'error', 'code_short'); end if;
    insert into public.emp_codes(team_id, emp_id, code_hash, disabled, code_len, updated_at)
    values (p_team, p_emp, extensions.crypt(nc, extensions.gen_salt('bf')), coalesce(p_disabled, false), length(nc), now())
    on conflict (team_id, emp_id) do update
      set code_hash = excluded.code_hash, disabled = excluded.disabled, code_len = excluded.code_len, updated_at = now();
  elsif p_disabled is not null then
    update public.emp_codes set disabled = p_disabled, updated_at = now() where team_id = p_team and emp_id = p_emp;
  end if;

  select exists(select 1 from public.emp_codes where team_id = p_team and emp_id = p_emp) into has;
  return jsonb_build_object('ok', true, 'has', has);
end $$;

-- app_shared_code
drop function if exists public.app_shared_code(text, text, boolean);
create or replace function public.app_shared_code(p_team text, p_code text, p_on boolean, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  update team_state set data = jsonb_set(coalesce(data,'{}'::jsonb), '{meta}', coalesce(data->'meta','{}'::jsonb) || jsonb_build_object('staffCodeOn', coalesce(p_on, true)), true), updated_at = now() where team_id = p_team;
  return jsonb_build_object('ok', true, 'staffCodeOn', public._staff_on(p_team));
end $$;

-- app_att_geo (حضور الموقع)
drop function if exists public.app_att_geo(text, text, text, text);
create or replace function public.app_att_geo(p_team text, p_code text, p_emp text, p_date text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; emp jsonb; cur text; today text; st text; at timestamptz;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  today := to_char((now() at time zone 'Africa/Cairo')::date, 'YYYY-MM-DD');
  if p_date is null or p_date <> today then return jsonb_build_object('ok', false, 'error', 'bad_date'); end if;
  if public._day_locked(p_team, p_date::date) then return jsonb_build_object('ok', false, 'error', 'locked_day'); end if;
  select data into d from team_state where team_id = p_team for update;
  if d is null then return jsonb_build_object('ok', false, 'error', 'no_team'); end if;
  select v into emp from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) v where v->>'id' = p_emp;
  if emp is null then return jsonb_build_object('ok', false, 'error', 'no_emp'); end if;
  cur := coalesce(emp->'att'->>p_date, '');
  if cur <> '' then return jsonb_build_object('ok', true, 'recorded', false, 'status', cur); end if;
  st := coalesce(emp->>'status', '');
  if (st = 'leave' or st = 'off') and coalesce(emp->>'statusDate','') = p_date then
    return jsonb_build_object('ok', true, 'recorded', false, 'status', st);
  end if;
  at := now();
  emp := jsonb_set(emp, '{att}', coalesce(emp->'att','{}'::jsonb) || jsonb_build_object(p_date,'present'), true);
  emp := jsonb_set(emp, '{attSrc}', coalesce(emp->'attSrc','{}'::jsonb) || jsonb_build_object(p_date,'geo'), true);
  emp := jsonb_set(emp, '{attAt}', coalesce(emp->'attAt','{}'::jsonb) || jsonb_build_object(p_date, to_jsonb(at)), true);
  emp := jsonb_set(emp, '{checkIn}', to_jsonb(public._cairo_clock(at)), true);
  emp := jsonb_set(emp, '{status}', to_jsonb('present'::text), true);
  emp := jsonb_set(emp, '{statusDate}', to_jsonb(p_date), true);
  d := jsonb_set(d, '{employees}', (select jsonb_agg(case when v->>'id' = p_emp then emp else v end) from jsonb_array_elements(d->'employees') v), true);
  update team_state set data = d, updated_at = now() where team_id = p_team;
  return jsonb_build_object('ok', true, 'recorded', true, 'status', 'present');
end $$;
grant execute on function public.app_att_geo(text, text, text, text, text) to anon;

-- الصور
drop function if exists public.app_photo_set(text, text, text, text);
create or replace function public.app_photo_set(p_team text, p_code text, p_emp text, p_data text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  if p_data is null or length(p_data) < 50 then
    delete from public.team_photos where team_id = p_team and emp_id = p_emp;
    return jsonb_build_object('ok', true, 'removed', true);
  end if;
  if length(p_data) > 400000 then return jsonb_build_object('ok', false, 'error', 'too_large'); end if;
  if p_data not like 'data:image/%' then return jsonb_build_object('ok', false, 'error', 'bad_type'); end if;
  insert into public.team_photos(team_id, emp_id, data, updated_at)
  values (p_team, p_emp, p_data, now())
  on conflict (team_id, emp_id) do update set data = excluded.data, updated_at = now();
  return jsonb_build_object('ok', true, 'bytes', length(p_data));
end $$;

drop function if exists public.app_photos(text, text);
create or replace function public.app_photos(p_team text, p_code text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; out_photos jsonb;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then
    return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end);
  end if;
  select coalesce(jsonb_object_agg(emp_id, data), '{}'::jsonb) into out_photos
  from public.team_photos where team_id = p_team;
  return jsonb_build_object('ok', true, 'photos', out_photos);
end $$;

grant execute on function public._locked(text, text) to anon;
grant execute on function public._role_for(text, text, text) to anon;
grant execute on function public.app_get(text, text, text) to anon;
grant execute on function public.app_patch(text, text, jsonb, text) to anon;
grant execute on function public.app_emp_code(text, text, text, text, boolean, text) to anon;
grant execute on function public.app_shared_code(text, text, boolean, text) to anon;
grant execute on function public.app_att_geo(text, text, text, text, text) to anon;
grant execute on function public.app_photos(text, text, text) to anon;
grant execute on function public.app_photo_set(text, text, text, text, text) to anon;
