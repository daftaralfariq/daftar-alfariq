-- ============================================================
-- إصلاح: الموظف كان بيشوف الجدول كله شرطات
-- app_get للفرع بتاع الموظف (emp/staff) كان بيبعت team_schedule من غير حقل weeks،
-- فالجدول في وضع الموظف كان بيقرا emp.weeks (مش موجود) ويعرض «—» في كل خانة.
-- المدير والتقرير كانوا شغالين لأن فرعهم بيرجّع employees كاملة بالـweeks.
-- الإصلاح: team_schedule بقى فيه weeks كمان. النسخة الكاملة للدالة تحت.
-- ============================================================

CREATE OR REPLACE FUNCTION public.app_get(p_team text, p_code text, p_device text DEFAULT NULL::text, p_emp text DEFAULT NULL::text)
 RETURNS jsonb
 LANGUAGE plpgsql
 SECURITY DEFINER
 SET search_path TO 'public', 'extensions'
AS $function$
declare
  r text; d jsonb; u timestamptz; me text;
  c_today date; c_week_start date;
  t_from timestamptz; w_from timestamptz;
  today_rows jsonb; week_rows jsonb; locks jsonb;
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
    d := jsonb_build_object(
      'employees', case when me is null then '[]'::jsonb else coalesce((
        select jsonb_agg(e) from jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) e
        where e->>'id' = me), '[]'::jsonb) end,
      'team_schedule', coalesce((
        select jsonb_agg(jsonb_build_object(
          'id', e->>'id', 'name', e->>'name', 'role', e->>'role',
          'dept', e->>'dept', 'schedule', coalesce(e->'schedule','[]'::jsonb), 'weeks', coalesce(e->'weeks','{}'::jsonb)))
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

    select coalesce(jsonb_agg(jsonb_build_object('day', day, 'locked_at', locked_at) order by day desc), '[]'::jsonb)
      into locks
    from public.app_day_locks
    where team_id = p_team and reopened_at is null and day > c_today - interval '180 days';

    d := d || jsonb_build_object(
      'emp_codes', coalesce((select jsonb_object_agg(emp_id, jsonb_build_object('disabled', disabled, 'len', code_len)) from emp_codes where team_id = p_team), '{}'::jsonb),
      'presence', coalesce((select jsonb_agg(jsonb_build_object('id', emp_id, 'inside', inside, 'age', extract(epoch from (now() - at))::int)) from public.presence where team_id = p_team and at > now() - interval '2 hours'), '[]'::jsonb),
      'logins', jsonb_build_object('today', today_rows, 'week', week_rows, 'today_start', t_from, 'week_start', w_from),
      'day_locks', locks
    );
  end if;

  return jsonb_build_object('ok', true, 'role', r, 'emp_id', coalesce(me, public._emp_for(p_team, p_code)), 'data', d, 'updated_at', u);
end $function$
;
