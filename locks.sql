-- ============================================================
-- تأكيد اليوم (قفل اليوم): المدير بيأكد يوم، فمفيش تعديل حضور ولا إجازة فيه لحد ما يفتحه
-- يتطبق بعد: rbac.sql, notes.sql
-- القواعد:
--   1) التأكيد والفتح للمدير بس، والفتح بيتسجل بوقته.
--   2) اليوم المتأكد: app_att_geo بيرفض، وapp_patch بيرفض أي تغيير حضور أو إجازة فيه.
--   3) التأكيد سجل مش حالة: مش بيغيّر شغل/إجازة/راحة لحد.
-- ============================================================

create table if not exists public.app_day_locks (
  team_id text not null,
  day date not null,
  locked_at timestamptz not null default now(),
  locked_by text default 'manager',
  reopened_at timestamptz,
  reopened_by text,
  primary key (team_id, day)
);
alter table public.app_day_locks enable row level security;
revoke all on public.app_day_locks from anon, authenticated;

create or replace function public._day_locked(p_team text, p_day date)
returns boolean language sql security definer set search_path = public, extensions as $$
  select exists(select 1 from public.app_day_locks where team_id = p_team and day = p_day and reopened_at is null);
$$;

-- تأكيد اليوم (مدير)
create or replace function public.app_day_confirm(p_team text, p_code text, p_day date, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  if p_day is null then return jsonb_build_object('ok', false, 'error', 'bad_day'); end if;
  insert into public.app_day_locks(team_id, day, locked_at, locked_by, reopened_at, reopened_by)
  values (p_team, p_day, now(), 'manager', null, null)
  on conflict (team_id, day) do update
    set locked_at = now(), locked_by = 'manager', reopened_at = null, reopened_by = null;
  return jsonb_build_object('ok', true, 'day', p_day, 'locked', true);
end $$;

-- فتح اليوم المتأكد (مدير) — بيتسجل وقته
create or replace function public.app_day_reopen(p_team text, p_code text, p_day date, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; hit int;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
  if r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  update public.app_day_locks
     set reopened_at = now(), reopened_by = 'manager'
   where team_id = p_team and day = p_day and reopened_at is null;
  get diagnostics hit = row_count;
  return jsonb_build_object('ok', true, 'day', p_day, 'locked', false, 'reopened', hit);
end $$;

grant execute on function public.app_day_confirm(text, text, date, text) to anon;
grant execute on function public.app_day_reopen(text, text, date, text) to anon;

-- app_get: المدير بياخد أيام الشهر المتأكدة
drop function if exists public.app_get(text, text, text, text);
create or replace function public.app_get(p_team text, p_code text, p_device text default null, p_emp text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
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
end $$;
grant execute on function public.app_get(text, text, text, text) to anon;

-- app_patch: ممنوع أي تغيير حضور أو إجازة في يوم متأكد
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

  -- حضور في يوم متأكد؟
  if p_patch ? 'employees' then
    if exists (
      select 1
      from jsonb_array_elements(p_patch->'employees') ne
      join jsonb_array_elements(coalesce(d->'employees','[]'::jsonb)) oe on oe->>'id' = ne->>'id'
      cross join lateral jsonb_each(coalesce(ne->'att','{}'::jsonb)) na
      where na.key ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
        and coalesce(oe->'att'->>na.key, '') <> coalesce(na.value #>> '{}', '')
        and public._day_locked(p_team, na.key::date)
    ) then return jsonb_build_object('ok', false, 'error', 'locked_day'); end if;
  end if;

  -- إجازة جديدة أو معدّلة في يوم متأكد؟
  if p_patch ? 'leaves' then
    if exists (
      select 1
      from jsonb_array_elements(p_patch->'leaves') nl,
           lateral (select nl->>'from' as f, nl->>'to' as t2) x
      where x.f ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' and x.t2 ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
        and exists (
          select 1 from public.app_day_locks l
          where l.team_id = p_team and l.reopened_at is null
            and l.day between x.f::date and x.t2::date
        )
    ) then return jsonb_build_object('ok', false, 'error', 'locked_day'); end if;
  end if;

  -- حذف إجازة في يوم متأكد؟
  if p_patch ? 'leaves_deleted' then
    if exists (
      select 1
      from jsonb_array_elements_text(p_patch->'leaves_deleted') del
      join jsonb_array_elements(coalesce(d->'leaves','[]'::jsonb)) ol on ol->>'id' = del.value
      where (ol->>'from') ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' and (ol->>'to') ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'
        and exists (
          select 1 from public.app_day_locks l
          where l.team_id = p_team and l.reopened_at is null
            and l.day between (ol->>'from')::date and (ol->>'to')::date
        )
    ) then return jsonb_build_object('ok', false, 'error', 'locked_day'); end if;
  end if;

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

-- الحضور التلقائي من الموقع: مرفوض في يوم متأكد
create or replace function public.app_att_geo(p_team text, p_code text, p_emp text, p_date text)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; emp jsonb; cur text; today text; st text; at timestamptz;
begin
  r := public._role_for(p_team, p_code);
  if r is null then return jsonb_build_object('ok', false, 'error', 'bad_code'); end if;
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
grant execute on function public.app_att_geo(text, text, text, text) to anon;

-- طلب إجازة: مرفوض لو بيغطي يوم متأكد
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

  if exists (
    select 1 from public.app_day_locks l
    where l.team_id = p_team and l.reopened_at is null
      and l.day between p_from::date and p_to::date
  ) then return jsonb_build_object('ok', false, 'error', 'locked_day'); end if;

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

-- النسخة اللي التطبيق بيناديها فعلاً (بتحتوي على p_device): نفس القواعد + قفل اليوم
drop function if exists public.app_att_geo(text, text, text, text, text);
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
