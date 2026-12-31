create extension if not exists pgcrypto with schema extensions;

create table if not exists public.team_state (
  team_id text primary key,
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);

create table if not exists public.team_codes (
  team_id text primary key,
  manager_hash text not null,
  staff_hash text not null,
  created_at timestamptz not null default now()
);

alter table public.team_state enable row level security;
alter table public.team_codes enable row level security;
revoke all on public.team_state from anon, authenticated;
revoke all on public.team_codes from anon, authenticated;

create or replace function public.app_status(p_team text)
returns jsonb language sql security definer set search_path = public, extensions as $$
  select jsonb_build_object('ok', true, 'setup', exists(select 1 from team_codes where team_id = p_team));
$$;

create or replace function public._role_for(p_team text, p_code text)
returns text language plpgsql security definer set search_path = public, extensions as $$
declare c record;
begin
  if p_code is null or length(btrim(p_code)) < 4 then return null; end if;
  select * into c from team_codes where team_id = p_team;
  if not found then return null; end if;
  if extensions.crypt(btrim(p_code), c.manager_hash) = c.manager_hash then return 'manager'; end if;
  if extensions.crypt(btrim(p_code), c.staff_hash) = c.staff_hash then return 'staff'; end if;
  return null;
end $$;

create or replace function public.app_setup(p_team text, p_staff_code text, p_manager_code text)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
begin
  if exists (select 1 from team_codes where team_id = p_team) then
    return jsonb_build_object('ok', false, 'error', 'already_setup');
  end if;
  if length(btrim(coalesce(p_staff_code,''))) < 4 or length(btrim(coalesce(p_manager_code,''))) < 4 then
    return jsonb_build_object('ok', false, 'error', 'code_too_short');
  end if;
  if btrim(p_staff_code) = btrim(p_manager_code) then
    return jsonb_build_object('ok', false, 'error', 'codes_same');
  end if;
  insert into team_codes(team_id, manager_hash, staff_hash)
  values (p_team, extensions.crypt(btrim(p_manager_code), extensions.gen_salt('bf')), extensions.crypt(btrim(p_staff_code), extensions.gen_salt('bf')));
  insert into team_state(team_id, data) values (p_team, '{}'::jsonb) on conflict (team_id) do nothing;
  return jsonb_build_object('ok', true);
end $$;

create or replace function public.app_get(p_team text, p_code text)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; u timestamptz;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end); end if;
  select data, updated_at into d, u from team_state where team_id = p_team;
  return jsonb_build_object('ok', true, 'role', r, 'data', coalesce(d, '{}'::jsonb), 'updated_at', u);
end $$;

create or replace function public._merge_by_id(base jsonb, patch jsonb)
returns jsonb language plpgsql immutable as $$
declare e jsonb; res jsonb; hit boolean;
begin
  res := coalesce(base, '[]'::jsonb);
  if patch is null or jsonb_typeof(patch) <> 'array' then return res; end if;
  for e in select value from jsonb_array_elements(patch) loop
    select exists(select 1 from jsonb_array_elements(res) v where v->>'id' = e->>'id') into hit;
    if hit then
      res := (select coalesce(jsonb_agg(case when v->>'id' = e->>'id' then e else v end order by ord), '[]'::jsonb)
              from jsonb_array_elements(res) with ordinality as t(v, ord));
    else
      res := res || jsonb_build_array(e);
    end if;
  end loop;
  return res;
end $$;

create or replace function public._drop_ids(base jsonb, ids jsonb)
returns jsonb language sql immutable as $$
  select coalesce(jsonb_agg(v order by ord), '[]'::jsonb)
  from jsonb_array_elements(coalesce(base, '[]'::jsonb)) with ordinality as t(v, ord)
  where not exists (select 1 from jsonb_array_elements_text(coalesce(ids, '[]'::jsonb)) x where x = v->>'id');
$$;

create or replace function public.app_patch(p_team text, p_code text, p_patch jsonb, p_device text default null)
returns jsonb language plpgsql security definer set search_path = public, extensions as $$
declare r text; d jsonb; u timestamptz;
begin
  r := public._role_for(p_team, p_code, p_device);
  if r is null then return jsonb_build_object('ok', false, 'error', case when public._locked(p_team, p_device) then 'locked' else 'bad_code' end); end if;

  if (p_patch ? 'employees') or (p_patch ? 'employees_deleted') or (p_patch ? 'meta') then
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

grant execute on function public.app_status(text) to anon;
grant execute on function public.app_setup(text, text, text) to anon;
grant execute on function public.app_get(text, text) to anon;
grant execute on function public.app_patch(text, text, jsonb, text) to anon;
