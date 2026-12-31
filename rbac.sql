-- ============================================================
-- صلاحيات الموظف على مستوى الداتا: الموظف مايشوفش أرقام الفريق،
-- ولا حضور زمايله، ولا سجل الدخول، ولا نبضات حد، ولا طلبات إجازة غيره.
-- يتطبق بعد: logins.sql (وبعده presence.sql / emp_codes.sql)
--
-- القواعد:
--   1) كود المدير: كل حاجة زي الأول.
--   2) الكود الشخصي: صاحب الكود بس (سجله + إجازاته + جدول الفريق للعرض).
--   3) كود الفريق: زي الكود الشخصي بالظبط، بس بالاسم اللي الطالب بيقوله (p_emp)
--      ولو مفيش اسم: الجدول بس، ومن غير أي أرقام ولا أسماء حضور.
--   4) app_patch: الموظفين والميتا والإجازات كلها للمدير بس.
--   5) طلب الإجازة للموظف بقى RPC لوحده، وبيتسجل باسمه هو بس.
-- ============================================================

drop function if exists public.app_get(text, text, text);
drop function if exists public.app_get(text, text, text, text);

create or replace function public.app_get(p_team text, p_code text, p_device text default null, p_emp text default null)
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
  elsif r = 'staff' then
    me := null;
    if p_emp is not null and length(btrim(p_emp)) between 1 and 40 then
      select e->>'id' into me
      from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) e
      where e->>'id' = btrim(p_emp)
      limit 1;
    end if;
  end if;

  if r in ('emp', 'staff') then
    -- الموظف: سجله هو، جدول الفريق للعرض، وإجازاته هو. مفيش نبضات ولا سجل دخول ولا أرقام فريق.
    d := jsonb_build_object(
      'employees', case when me is null then '[]'::jsonb else coalesce((
        select jsonb_agg(e) from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) e
        where e->>'id' = me), '[]'::jsonb) end,
      'team_schedule', coalesce((
        select jsonb_agg(jsonb_build_object(
          'id', e->>'id', 'name', e->>'name', 'role', e->>'role',
          'dept', e->>'dept', 'schedule', coalesce(e->'schedule','[]'::jsonb)))
        from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) e), '[]'::jsonb),
      'leaves', case when me is null then '[]'::jsonb else coalesce((
        select jsonb_agg(l) from jsonb_array_elements(coalesce(d->'leaves','[]'::jsonb)) l
        where l->>'empId' = me), '[]'::jsonb) end,
      'meta', jsonb_build_object('staffCodeOn', coalesce(d->'meta'->>'staffCodeOn', 'true') <> 'false')
    );
  elsif r = 'manager' then
    c_today := (now() at time zone 'Africa/Cairo')::date;
    c_week_start := c_today - (extract(dow from c_today)::int);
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

  return jsonb_build_object('ok', true, 'role', r, 'emp_id', coalesce(me, public._emp_for(p_team, p_code)), 'data', d, 'updated_at', u);
end $$;

grant execute on function public.app_get(text, text, text, text) to anon;

-- app_patch: الإجازات بقت للمدير بس (الموظف عنده app_leave_request)
create or replace function public.app_patch(p_team text, p_code text, p_patch jsonb, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; u timestamptz;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end); end if;

  if (p_patch ? 'employees') or (p_patch ? 'employees_deleted') or (p_patch ? 'meta')
     or (p_patch ? 'leaves') or (p_patch ? 'leaves_deleted') then
    if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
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

-- طلب إجازة من الموظف: بيتسجل باسمه هو بس، وحالته pending دايمًا
drop function if exists public.app_leave_request(text, text, text, text, text, text, text);

create or replace function public.app_leave_request(p_team text, p_code text, p_emp text, p_type text, p_from text, p_to text, p_reason text, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; me text; lid text; l jsonb;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;

  if r = 'emp' then
    me := public._emp_for(p_team, p_code);
  else
    if p_emp is null then return jsonb_build_object('ok', false, 'error', 'no_emp'); end if;
    select e->>'id' into me
    from team_state t, jsonb_array_elements(coalesce(t.data->'employees','[]'::jsonb)) e
    where t.team_id = p_team and e->>'id' = btrim(p_emp)
    limit 1;
    if me is null then return jsonb_build_object('ok', false, 'error', 'no_emp'); end if;
  end if;

  if p_from is null or p_to is null
     or p_from !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
     or p_to !~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
     or p_to < p_from then
    return jsonb_build_object('ok', false, 'error', 'bad_dates');
  end if;

  lid := 'l' || (extract(epoch from clock_timestamp()) * 1000)::bigint;
  l := jsonb_build_object(
    'id', lid, 'empId', me,
    'type', coalesce(nullif(btrim(p_type), ''), 'سنوية'),
    'from', p_from, 'to', p_to,
    'reason', coalesce(btrim(p_reason), ''),
    'status', 'pending',
    'createdAt', to_char(now() at time zone 'Africa/Cairo', 'YYYY-MM-DD')
  );

  update team_state
     set data = jsonb_set(coalesce(data, '{}'::jsonb), '{leaves}', coalesce(data->'leaves', '[]'::jsonb) || jsonb_build_array(l), true),
         updated_at = now()
   where team_id = p_team;

  return jsonb_build_object('ok', true, 'id', lid, 'emp', me);
end $$;

grant execute on function public.app_leave_request(text, text, text, text, text, text, text, text) to anon;

-- شيل النسخة القديمة اللي بتاخد p_device: كانت بتسمح لكود الفريق يعدّل إجازات أي حد
