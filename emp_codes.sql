-- أكواد شخصية لكل موظف + سويتش الكود المشترك
create table if not exists public.emp_codes (
  team_id text not null,
  emp_id text not null,
  code_hash text not null,
  disabled boolean not null default false,
  updated_at timestamptz not null default now(),
  primary key (team_id, emp_id)
);
alter table public.emp_codes enable row level security;
revoke all on public.emp_codes from anon, authenticated;

create or replace function public._emp_for(p_team text, p_code text)
returns text language sql security definer set search_path = public, extensions as $$
  select emp_id from public.emp_codes
  where team_id = p_team and disabled = false
    and length(btrim(coalesce(p_code, ''))) >= 4
    and code_hash = extensions.crypt(btrim(p_code), code_hash)
  limit 1;
$$;

create or replace function public._staff_on(p_team text)
returns boolean language sql security definer set search_path = public, extensions as $$
  select coalesce((select (data->'meta'->>'staffCodeOn')::boolean from public.team_state where team_id = p_team), true);
$$;

create or replace function public._role_for(p_team text, p_code text)
returns text language plpgsql security definer set search_path = public, extensions as $$
declare c record;
begin
  if p_code is null or length(btrim(p_code)) < 4 then return null; end if;
  select * into c from team_codes where team_id = p_team;
  if found then
    if extensions.crypt(btrim(p_code), c.manager_hash) = c.manager_hash then return 'manager'; end if;
    if public._staff_on(p_team) and extensions.crypt(btrim(p_code), c.staff_hash) = c.staff_hash then return 'staff'; end if;
  end if;
  if public._emp_for(p_team, p_code) is not null then return 'emp'; end if;
  return null;
end $$;

create or replace function public.app_get(p_team text, p_code text)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; u timestamptz; me text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end); end if;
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
    d := d || jsonb_build_object('emp_codes', coalesce((select jsonb_object_agg(emp_id, jsonb_build_object('disabled', disabled)) from emp_codes where team_id = p_team), '{}'::jsonb));
  end if;
  return jsonb_build_object('ok', true, 'role', r, 'emp_id', public._emp_for(p_team, p_code), 'data', d, 'updated_at', u);
end $$;

create or replace function public.app_patch(p_team text, p_code text, p_patch jsonb, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; u timestamptz; me text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end); end if;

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

create or replace function public.app_emp_code(p_team text, p_code text, p_emp text, p_new_code text, p_disabled boolean)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; has boolean;
begin
  r := public._role_for(p_team, p_code);
  if r is null or r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  if p_new_code is not null and length(btrim(p_new_code)) >= 4 then
    insert into emp_codes(team_id, emp_id, code_hash, disabled, updated_at)
    values (p_team, p_emp, extensions.crypt(btrim(p_new_code), extensions.gen_salt('bf')), coalesce(p_disabled, false), now())
    on conflict (team_id, emp_id) do update set code_hash = excluded.code_hash, disabled = excluded.disabled, updated_at = now();
  elsif p_disabled is not null then
    update emp_codes set disabled = p_disabled, updated_at = now() where team_id = p_team and emp_id = p_emp;
  end if;
  select exists(select 1 from emp_codes where team_id = p_team and emp_id = p_emp) into has;
  return jsonb_build_object('ok', true, 'has', has);
end $$;

create or replace function public.app_shared_code(p_team text, p_code text, p_on boolean)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text;
begin
  r := public._role_for(p_team, p_code);
  if r is null or r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  update team_state set data = jsonb_set(coalesce(data,'{}'::jsonb), '{meta}', coalesce(data->'meta','{}'::jsonb) || jsonb_build_object('staffCodeOn', coalesce(p_on, true)), true), updated_at = now() where team_id = p_team;
  return jsonb_build_object('ok', true, 'staffCodeOn', public._staff_on(p_team));
end $$;

grant execute on function public.app_get(text, text) to anon;
grant execute on function public.app_patch(text, text, jsonb, text) to anon;
grant execute on function public.app_emp_code(text, text, text, text, boolean) to anon;
grant execute on function public.app_shared_code(text, text, boolean) to anon;
grant execute on function public._emp_for(text, text) to anon;
grant execute on function public._staff_on(text) to anon;
grant execute on function public._role_for(text, text) to anon;
create or replace function public.app_emp_code(p_team text, p_code text, p_emp text, p_new_code text, p_disabled boolean)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; has boolean;
begin
  r := public._role_for(p_team, p_code);
  if r is null or r <> 'manager' then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  if p_new_code is null and p_disabled is null then
    delete from emp_codes where team_id = p_team and emp_id = p_emp;
  elsif length(btrim(coalesce(p_new_code, ''))) >= 4 then
    insert into emp_codes(team_id, emp_id, code_hash, disabled, updated_at)
    values (p_team, p_emp, extensions.crypt(btrim(p_new_code), extensions.gen_salt('bf')), coalesce(p_disabled, false), now())
    on conflict (team_id, emp_id) do update set code_hash = excluded.code_hash, disabled = excluded.disabled, updated_at = now();
  elsif p_disabled is not null then
    update emp_codes set disabled = p_disabled, updated_at = now() where team_id = p_team and emp_id = p_emp;
  end if;
  select exists(select 1 from emp_codes where team_id = p_team and emp_id = p_emp) into has;
  return jsonb_build_object('ok', true, 'has', has);
end $$;

create or replace function public.app_att_geo(p_team text, p_code text, p_emp text, p_date text)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; emp jsonb; cur text; today text; st text; me text;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end); end if;
  if r = 'emp' then
    me := public._emp_for(p_team, p_code);
    if me is null or me <> p_emp then return jsonb_build_object('ok', false, 'error', 'forbidden'); end if;
  end if;
  today := to_char((now() at time zone 'Africa/Cairo')::date, 'YYYY-MM-DD');
  if p_date is null or p_date <> today then return jsonb_build_object('ok', false, 'error', 'bad_date'); end if;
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
  emp := jsonb_set(emp, '{att}', coalesce(emp->'att','{}'::jsonb) || jsonb_build_object(p_date,'present'), true);
  emp := jsonb_set(emp, '{attSrc}', coalesce(emp->'attSrc','{}'::jsonb) || jsonb_build_object(p_date,'geo'), true);
  emp := jsonb_set(emp, '{status}', to_jsonb('present'::text), true);
  emp := jsonb_set(emp, '{statusDate}', to_jsonb(p_date), true);
  d := jsonb_set(d, '{employees}', (select jsonb_agg(case when v->>'id' = p_emp then emp else v end) from jsonb_array_elements(d->'employees') v), true);
  update team_state set data = d, updated_at = now() where team_id = p_team;
  return jsonb_build_object('ok', true, 'recorded', true, 'status', 'present');
end $$;
grant execute on function public.app_emp_code(text, text, text, text, boolean) to anon;
grant execute on function public.app_att_geo(text, text, text, text) to anon;
